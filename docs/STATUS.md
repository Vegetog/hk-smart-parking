# 实际进度

更新：2026-10-02。核心技术实现、完整来源导入和本地交付已完成；真实团队信息与线上课程交付等待补齐。未进行课程提交。

| 模块 | 实际状态与证据 |
|---|---|
| 工程与数据库 | MySQL 8.4.11 / InnoDB / READ COMMITTED；全新 verify_hk_parking 空库迁移、真实导入及两玩家 API 闭环成功 |
| 业务后端 | OPS 01–15 已实现，75 项真实 MySQL 测试通过；见 evidence/tests.xml |
| Gemini | 用户指定外部密钥文件；模型 gemini-3.1-flash-lite 已实际提取；相同完整输入可复用候选，保留逐车场审计 |
| 车型 | P/M/L/H/C/T/B 七类均有厂家高度和明确版本；H 的错误候选已停用；车型更新不改旧车 |
| 车场 | 554 个来源已全部处理；47 个车场发布，507 个不支持，最终 0 错误；见 SOURCE_COVERAGE.md |
| 页面 | 地图、登录、车库、停车、预约、经营和钱包已实现；移动端 390×844 无横向溢出 |
| 真实业务闭环 | 双玩家真实停车 706 秒；真实预约自动开始/结束；真实 A 类剩余 1 位时并发请求仅一个成功；购车/回收/退出通过 |
| 性能 | 5 万条合成流水索引实验；地图批量查询 7 SQL；顺序 API 请求中位 11.77 ms / P95 19.01 ms |
| 容器 | API、Web 与三类调度器均以容器运行；本地 8080 页面、真实来源同步与数据库健康检查通过 |
| 报告 | 九项结构的可编辑英文 Markdown 和英文 PDF，含关系图及实际测试/截图；团队信息待补 |
| 视频 | 实际生成 540 秒、1280×720、H.264/AAC 技术草稿；系统合成英文旁白，另保留真实操作录屏 |
| 线上交付 | 用户已要求发布第一版；私有仓库 Vegetog/hk-smart-parking，main 分支与 v0.1.0 技术交付；报告和视频草稿通过 Release 分享，组员邀请与课程访问权限仍待落实；真实组号、成员专业/贡献、截止日期和提交回执未提供 |

## 验证边界

- 自动测试使用独立 test_hk_parking 数据库，合成夹具和可控时钟不进入真实演示库。
- 索引实验与 API 延迟只证明记录的查询、数据规模与本机环境，不代表生产负载测试。
- 首批 5 个车场的查询实验和历史截图保留当时状态；后续导入改变车场数量，不能用旧截图推断当前覆盖。
- API、Gemini、调度和来源失败均可能使某次操作不可用；不伪造空位或来源更新时间。
- 75 项测试与 T01–T18 的逐项映射见 ACCEPTANCE.md；不表示所有故障组合均已穷尽，另一位成员复现及教师最终格式复核仍保留待办。
- 本地实现、报告草稿和视频草稿不等于完成教师平台提交。

## 主要证据

- evidence/live-capacity-race.json：真实来源 26 位，通过 25 次正常停车剩 1 位，并发结果 201/409；清理成功。

- evidence/clean-database.json：全新独立数据库、实际外部导入和带 CSRF 的 API 复现。

- evidence/real-settlement.json：实际时长、唯一付款与收益。
- evidence/real-reservation.json：实际 15:35:02 启动、15:40:00 自动结束、唯一免费账单。
- evidence/lifecycle-wallet.png：购车 -500、回收 +250；退出后会话撤销。
- evidence/ledger-integrity.json：余额与流水、活动车辆/经营权唯一性、已完成停车收费单核对。
- evidence/query-benchmark.json、api-benchmark.json、map-query-count.json：实验配置和原始测量。
- docs/report/XXXX-report-draft.pdf、docs/video/parking-technical-demo-draft.mp4：本地交付草稿。

本轮补充验收修复地图非法参数、退出重放，并通过 migration 0002 固定标识比较规则。容器重新构建；最新环境与接口证据见 evidence/runtime-environment.json、evidence/container-audit.json。复现命令与历史测量版本边界见 REPRODUCIBILITY.md。

2026-10-02 英文化：用户确认界面、报告和视频均用英文。UI、API 提示、车场英文名称/地址、车型显示说明、报告和旁白已切换；旧原始证据及用户昵称保持原文。migration 0003 从已发布原始记录恢复英文地址，不改变费率或业务状态。

英文交付验证：7 页英文 PDF 已逐页检查；9 分钟视频为 Daniel 英文合成旁白、1280×720 H.264/AAC。英文界面截图和 47 个车场/7 个车型标签检查见 evidence/english-ui.json；390×844 与桌面布局均无横向溢出。旧中文截图仅作为历史原始证据保留。

最终技术验收补充：75 项测试通过，覆盖收费周缺口/复杂规则/限高冲突拒绝、车场恢复无主、重叠预约拒绝、登录不赠币、失败同步不推进下架计数。当前账本仍一致。后续只读运维复核可运行 scripts/audit_operations.py；历史 BASIC 命令含早期失败，不能将最终 554 来源已处理描述为所有历史运行均成功。

2026-10-02 GitHub 首版：仓库 https://github.com/Vegetog/hk-smart-parking；版本入口 https://github.com/Vegetog/hk-smart-parking/releases/tag/v0.1.0。原有 75 项测试证据对应业务代码 c9cdfa1；本次仅更新交付与协作文档，不改变运行中的应用或玩家数据。
