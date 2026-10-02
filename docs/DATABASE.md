# 数据库设计与验证

实际运行 MySQL 8.4.11 / InnoDB / READ COMMITTED，数据库与 Python 会话时间为 UTC，收费时转换为 Asia/Hong_Kong。完整 DDL 由 Django 迁移生成，见 [schema.sql](schema.sql)。金额为 BIGINT 最小单位；原始 HKD 小时费为 DECIMAL，避免浮点累计误差。

## 核心关系

```mermaid
erDiagram
  Player ||--o{ AuthSession : authenticates
  Player ||--o{ CoinTransaction : owns
  Player ||--o{ PlayerVehicle : buys
  VehicleType ||--o{ VehicleModel : categorizes
  VehicleModel ||--o{ PlayerVehicle : specifies
  Player ||--o{ ParkingClaim : claims
  ParkingLot ||--o{ ParkingClaim : history
  ParkingLot ||--o{ ParkingAvailability : categories
  VehicleType ||--o{ ParkingAvailability : serves
  ParkingAvailability ||--o{ VacancySnapshot : observes
  ParkingAvailability ||--o{ RateVersion : versions
  RateVersion ||--|{ RateRule : contains
  PlayerVehicle ||--o{ Reservation : books
  ParkingAvailability ||--o{ Reservation : capacity
  PlayerVehicle ||--o{ ParkingSession : parks
  ParkingAvailability ||--o{ ParkingSession : occupies
  Reservation o|--o| ParkingSession : starts
  RateVersion ||--o{ ParkingSession : freezes
  Player o|--o{ ParkingSession : owner_at_start
  ParkingSession ||--o| ParkingCharge : settles
  ParkingCharge ||--o{ ChargeLine : itemizes
  RateRule ||--o{ ChargeLine : prices
  RawImport ||--o{ ExtractionResult : evidence
  ExtractionResult ||--o{ RateVersion : publishes
```

`RawImport` 为未通过筛选的候选也保留证据，不能强制先建立正式车场。`ExtractionResult.park` 可空。`ResourceLock` 是并发协调行；`IdempotencyRecord` 与业务写入同事务提交；`SyncRun` 保存导入作业状态。

## 规范化与保留策略

实体使用单列主键；车型规格与玩家车辆分开，车型更新建立新版本，避免修改已购车辆高度；停车场与车型/服务类别分开；报价版本与费率时段分开；预约与实际停车分开；结算头与逐小时收费行分开。这些关系避免将多值费用或重复车型规格嵌入玩家记录。

余额是为事务内快速校验保留的派生汇总，全部变化必须和唯一账本事件在同一事务提交。政府当前空位是历史快照的查询缓存，不包含本地占用。原始备注、证据及星期集合用 JSON 保持原文/规则结构，不作为任意业务关系的替代。逻辑删除玩家后释放昵称但保留旧 ID、结算、收入和车辆关联。

## 约束与并发

- 唯一 active_nickname_key，NFKC/casefold 在应用层规范化，结束游戏置 NULL。
- ParkingClaim 的 generated nullable unique `active_park_id` 保证同车场仅一个未释放经营权。
- ParkingSession 的 generated nullable unique `active_vehicle_id` 保证单车仅一个 ACTIVE Session。
- `ParkingAvailability(park,type,service_category)`、`RateVersion(availability,version)` 唯一；预约到 Session、Session 到 Charge 均最多一个。
- `CoinTransaction(player,type,reference)` 与 `IdempotencyRecord(scope,key)` 唯一，避免重试重复流水。
- 时间和金额合法性由 CHECK 及应用双层校验；历史外键使用 PROTECT，不能级联删去审计记录。

操作先在事务外发现受影响玩家、车场、车辆，创建持久锁行，再按固定顺序：幂等/昵称/车型目录 → 玩家 ID → 车场 ID → 车辆 ID 获取行锁。事务内重新发现参与者；若发现集合扩大，回滚重试。车型发布和购车共享目录锁，避免停售版本与购买并发时绕过状态复核。政府请求与 Gemini 调用在锁外，最终条件在锁内重新校验。死锁/锁等待超时有有限重试。

一次结算原子写入 Charge、ChargeLine、付款流水、冻结经营者收入、双方余额、Session 结束及关联预约完成。任一步异常都回滚。结束经营者账号不改变已开始 Session 的收益归属。

## 查询与索引实验

地图查询批量读取当前分类、活动停车计数、预约、启用费率及经营者；当前 5 个真实车场的列表请求为 **7 条 SQL**，证据 `evidence/map-query-count.json`，不随每个车场线性增加查询条数。高度、价格与可用性必须在同一车型分类上同时满足。

钱包流水实验使用与业务相同的 `WHERE player_id=? ORDER BY created_at DESC LIMIT 50` 查询形状，50,000 条固定种子合成记录、1,000 玩家、30 次热缓存测量，在会话局部临时表中测试，结束后删除临时表，不污染业务库。

| 方案 | 中位查询时间 |
|---|---:|
| 无玩家/时间联合索引 | 3.715 ms |
| `(player_id,created_at DESC)` 联合索引 | 0.257 ms |

原始 EXPLAIN、样本和配置见 `evidence/query-benchmark.json`；两种方案返回完全相同记录。此结果证明指定规模和分布下索引对该查询有效，不代表整站吞吐量、冷缓存性能或生产部署延迟。

## 可用于报告的查询

```sql
-- 一个玩家的车场收入，跨结算、停车、分类、车场连接，按车场聚合。
SELECT a.park_id, SUM(c.total_fee_coins) AS earned_minor
FROM parking_parkingcharge c
JOIN parking_parkingsession s ON s.id = c.session_id
JOIN parking_parkingavailability a ON a.id = s.availability_id
WHERE s.owner_at_start_id = ?
GROUP BY a.park_id;

-- 查找账本余额不一致；正常结果应为空。
SELECT p.id,p.coin_balance,COALESCE(SUM(t.amount),0) AS ledger_sum
FROM parking_player p LEFT JOIN parking_cointransaction t ON t.player_id=p.id
GROUP BY p.id,p.coin_balance
HAVING p.coin_balance <> COALESCE(SUM(t.amount),0);
```

## 身份比较规则

昵称先执行 NFKC、首尾去空白和 casefold，再写入 `active_nickname_key`。字段使用 MySQL 8 的 `utf8mb4_0900_bin`：大小写由上述规范化处理，重音仍可区分；José 和 Jose 是不同昵称。幂等 scope/key 使用同样的无尾空格折叠的二进制排序规则，按不透明字符串精确比较。迁移 0002 在字段级固定这一要求，不依赖服务器默认排序规则；现有容器的服务器默认值本身已经区分大小写和重音。

## 业务状态机

```mermaid
stateDiagram-v2
    [*] --> SCHEDULED: 创建预约
    SCHEDULED --> ACTIVE: 到时校验通过并创建停车
    SCHEDULED --> CANCELLED: 玩家在开始前取消
    SCHEDULED --> CANCELLED_BY_SYSTEM: 车场或类别失效
    SCHEDULED --> CANCELLED_BY_PLAYER_EXIT: 玩家结束游戏
    SCHEDULED --> FAILED: 到时校验失败或错过整个时段
    ACTIVE --> COMPLETED: 自动到期、玩家结束或系统清退
    state "FAILED_NO_CAPACITY / FAILED_DATA_STALE / FAILED_BALANCE / FAILED_INCOMPATIBLE / FAILED_MISSED" as FAILED
```

Reservation ACTIVE 期间恰好关联一个 ACTIVE ParkingSession。Session 只有 ACTIVE → COMPLETED，结束时必须原子生成唯一 ParkingCharge；免费单没有 ChargeLine 或金币流水。COMPLETED 不返回 ACTIVE，重试读取已有账单。

```mermaid
stateDiagram-v2
    [*] --> ACTIVE
    ACTIVE --> UNAVAILABLE: CLOSED、确定无规则、全部类别 C、连续两次完整同步下架
    UNAVAILABLE --> ACTIVE: 规则及来源重新通过校验
```

车场进入 UNAVAILABLE 时结算活动停车、取消未来预约并释放经营权。恢复后维持无主，旧 Claim 历史不会重新激活。玩家 ACTIVE → DELETED 需要显式确认且本人没有活动停车；撤销会话、释放昵称和经营权，但保留原 ID 及其历史收益。
