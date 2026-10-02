# 验收追踪

2026-10-02：真实 MySQL 测试 **75 passed in 7.65s**，原始输出见 [tests.xml](evidence/tests.xml)。表中列出已经取得的证据；一行包含多个目标时，不把某个测试通过扩大为所有故障组合均已证明。

| PLAN 编号 | 已执行证据 | 范围与边界 |
|---|---|---|
| T01 注册原子性 | test_api.py 的 session failure；test_plan_gates.py 的 no free park | 会话创建失败全部回滚；无空车场不留玩家、赠币或经营权 |
| T02 经营权竞争 | test_transactions.py 的 one claim；test_plan_gates.py 的 two different claims | 同车场只成功一次；不同车场竞争不越玩家上限，只有成功方扣款。测试将上限配置为 2，以相同规则覆盖边界；产品配置为 5 |
| T03 停车互斥 | test_transactions.py 的 last space；test_acceptance_edges.py 的 same vehicle；live-capacity-race.json | 多连接最后一位及同车跨车场竞争；另有真实政府 A 类空位下 HTTP 201/409 证据 |
| T04 购买和回收 | test_plan_gates.py 的 concurrent purchases、recycle retries、vehicle with activity | 余额恰好够一次时并发购买只有一次成功；退款唯一；预约和停车中的车不可回收 |
| T05 计费规则 | test_rules.py | 六个秒数边界；香港周五跨周六午夜；逐小时块起点选费率；250 组固定种子的区间参考计算 |
| T06 账本及归属 | test_transactions.py 的 negative settlement、free charge、exit income；real-settlement.json；ledger-integrity.json | 可负余额结算、原经营者收入、唯一零元单、明细和双方流水；实际 706 秒收费证据 |
| T07 结算竞争与回滚 | test_plan_gates.py 的 user/scheduler/cleanup、deadlock retry；test_api.py 的 income failure；test_transactions.py 的 idempotency | 三种结束入口并发只结算一次；注入数据库死锁错误验证重试前回滚；收入失败双方账本回滚 |
| T08 预约区间 | test_rules.py 的 half open、interval scan；test_plan_gates.py 的 closing time；test_sync_safety.py 的 adjacent booking | 最大同时重叠与独立逐时间点计算一致；相邻预约先结束再开始；不能跨已知关闭时间。未知营业时间按 decisions.md 的 OPEN 规则处理 |
| T09 hold 和直接停车 | test_transactions.py 的 hold conversion；test_transactions.py 的 direct_capacity 与 steal 请求断言 | hold 转 Session 不双扣；未来容量按已接受预约的最大重叠保留。现有 hold conversion 集成用例同时证明未来预约不扣地图当前空位、却拒绝抢占它的直接停车；区间算法另有独立参考计算 |
| T10 到时失败 | test_acceptance_edges.py 的 reservation failure；test_transactions.py 的 automatic end | 满位、来源陈旧、余额耗尽分别有失败状态且不收费；到期结束重试不重复结算 |
| T11 来源状态 | test_plan_gates.py 的 uncertain/empty/stale source、out of order source | A=0/-1、B=-1/0/1、C、未知、超过 300 秒均拒绝新停车；新接收不覆盖较新的来源时间 |
| T12 刷新 | test_plan_gates.py 的 refresh keeps local session、write preflight、manual refresh concurrency | 外部刷新保留本地 Session；接收缓存超过 60 秒才刷新；并发人工刷新合并；冷却拒绝重复请求 |
| T13 提取与版本 | test_sync_safety.py；test_rules.py 的 coverage；test_api.py 的 specification update；SOURCE_COVERAGE.md；data/vehicles/*-evidence.json | 失效规则不能被普通刷新恢复；ERROR 保留旧规则；拒绝候选留审计；七类高度证据；周覆盖缺口、已识别复杂收费、限高冲突分别拒绝；旧车版本不变。确定性校验不证明模型语义必然正确 |
| T14 下架与恢复 | test_acceptance_edges.py 的 two full source runs；test_transactions.py 的 cleanup；test_sync_safety.py 的 closed source | 局部同步不推进下架计数；两次完整缺失清退；来源关闭不依赖模型成功；结算和释放保留历史。补充集成断言证明重新发布后仍无主，旧经营权仅保留已释放历史；同步超时不推进下架计数 |
| T15 昵称与会话 | test_identity.py；test_acceptance_edges.py 的 expired session；test_transactions.py 的 signup idempotency | NFKC/空白/casefold、重音区别、并发同名只有一次赠币；登录不重复赠币；会话过期不释放经营权；软删除后新 ID 可复用昵称 |
| T16 接口边界 | test_api.py；test_map_queries.py；frontend/src/App.tsx | CSRF、HttpOnly、越权车辆、自己的经营车场、匿名和退出后未认证访问拒绝；退出回执不能恢复登录；非法地图参数返回 400。备注使用 React 文本子节点，未使用原文 HTML 注入；不是完整渗透测试 |
| T17 查询实验 | query-benchmark.json、api-benchmark.json、map-query-count.json；test_map_queries.py | 5 万行、固定种子、同结果索引对比；7 SQL 地图批量查询；历史 5 车场 HTTP 延迟；bbox 和稳定分页 |
| T18 复现与交付 | clean-database.json、容器与浏览器证据、报告和视频草稿 | 本机独立空库已复现；另一位成员/另一台机器复现、真实组员信息、发布权限及课程提交仍待完成 |

## 本轮发现和修复

- 非法地图筛选曾出现 500 或错误接受，五个针对性用例在修复前失败；现在统一返回 400。
- 结束游戏清除会话后，原请求重试曾返回 401；现在只允许同浏览器、同键返回原退出回执，不恢复认证权限。
- 昵称与幂等标识显式使用 `utf8mb4_0900_bin`，不依赖部署机器默认排序规则。原容器默认 `utf8mb4_0900_as_cs`，不能将本轮改进描述为此前已发生重音合并事故。
- 上述变更对应 migration 0002；DDL 和数据字典已同步。测试环境使用独立 test_hk_parking，演示库不注入测试时钟或伪造空位。

## 尚需真实团队完成

1. 填写组号、成员、本科专业和可核验的个人贡献。
2. 另一位组员根据 README 从空环境复现，并核查本表注明的边界。
3. 确认仓库发布位置，发布并检查代码与视频访问权限。
4. 用教师要求的真实组号生成最终报告名并提交课程平台，保留回执。

当前交付是可运行本地实现和材料草稿；上述事项未完成前，整体课程项目仍不标记完成。

2026-10-02 最后技术验收：75 项通过。运维只读快照见 evidence/operational-audit.json，保留历史同步成功/失败、最新提取结果和拒绝原因、来源/接收年龄及当前容器最近 30 分钟日志统计。短期日志无错误不代表历史从未出错。T18 的独立成员复现和正式课程交付仍未完成。
