# API 契约

前缀 `/api`，JSON 请求/响应。时间使用 ISO 8601 含时区；存储 UTC，收费按 Asia/Hong_Kong。金额同时返回整数 `*_minor` 和显示字符串；1 金币 = 100 最小单位。

## 会话与错误

先 `GET /bootstrap` 获取 CSRF token 和 `parking_client` cookie。写请求需 `X-CSRFToken` 与 `Idempotency-Key`（1–100 字符）。注册/登录返回 HttpOnly、SameSite=Lax 的 `parking_session` cookie，24 小时后失效。相同主体、键及请求内容只提交一次；重复请求返回原状态码/JSON。不同内容使用同键返回 409。事务失败不消耗键。scope/key 按精确字符串比较，区分大小写及尾部空格。结束游戏后，同一浏览器携带相同幂等键和 confirm:true 可重放 ended 回执，但不能恢复登录或访问其他业务；未知键或其他浏览器仍被拒绝。

错误 JSON：`{"detail":"可读原因","code":"稳定错误代码"}`。400 输入/前置条件错误，401 未登录，403 归属或 CSRF 错误，404 无此资源，409 并发冲突或状态不允许。Django 默认 CSRF 拒绝可能是 HTML；前端会提示重新加载。

| OPS | 方法及路径 | 输入 | 主要结果 |
|---|---|---|---|
| 01 | POST `/players` | `nickname` | player、会话、初始金币和经营权原子创建 |
| 02 | POST `/sessions` | `nickname` | player、会话；撤销旧会话 |
| 03 | GET `/parking-lots` | `q,type,district,height_mm,max_price,available=1,bbox,offset,limit` | results,total,districts；limit ≤100 |
| 04 | GET `/parking-lots/{id}` | — | 分类空位、收费版本/原文证据、限高、经营者 |
| 05 | POST `/vehicles` | `model_id` | vehicle_id,player |
| 06 | POST `/vehicles/{id}/recycle` | — | vehicle_id,player |
| 07 | POST `/parking-lots/{id}/claim` | — | claim_id,player |
| 08 | POST `/parking-sessions` | `vehicle_id,availability_id` | session_id,occupancy |
| 09 | POST `/parking-sessions/{id}/end` | — | charge（含逐小时明细）,player |
| 10 | POST `/reservations` | `vehicle_id,availability_id,start_at,end_at` | reservation_id,status |
| 11 | POST `/reservations/{id}/cancel` | — | reservation_id,status |
| 12 | GET `/my/reservations` | — | 预约状态和失败原因 |
| 13 | GET `/my/wallet` | — | player,transactions |
| 14 | GET `/my/claims` | — | 当前经营权、活动停车与累计收入 |
| 15 | POST `/end-game` | `confirm:true` | ended；撤销会话并保留历史 |

辅助：`GET /bootstrap`、`GET /health`、`GET /vehicle-models`、`GET /my/vehicles`、`GET /my/parking-sessions`、`POST /parking-lots/{id}/refresh`（30 秒冷却）。bbox 格式 west,south,east,north，须为有限、有序且在经纬度范围内的数值。车辆高度、最高价格不得为负；价格不得为 NaN/Infinity。

## 容量与预约

`occupancy.external` 是政府原值；`active` 为本地活动停车；`holds` 为已到时未启动预约。`effective=max(0,external-active-holds)` 仅在 A 类准确非负数时存在。`fresh` 判断来源更新时间不超过 300 秒。B=1 仅表示有位，不能替换准确数量。

`direct_capacity` 额外为全部已接受未来预约的最大并发数留出容量。当前有效空位仍按 PRD 原公式展示。预约为半开区间 `[start,end)`；相邻预约不重叠。自动启动会再次校验，失败保留 `FAILED_*` 状态，不扣费。开始后使用开始时费率版本及经营者。

`can_operate` 是公开条件提示，最终写事务还会检查玩家、车辆、归属、余额、营业时间、未来容量和锁后的最新数据。按钮状态不能作为成功保证。
