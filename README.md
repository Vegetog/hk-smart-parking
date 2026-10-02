# 泊嶼 — Hong Kong Parking Lab

DSC5003 数据库小组项目。使用政府真实停车场资料，在独立的本地账本上模拟车辆、经营权、停车、预约与金币结算。**不向现实停车场预留车位，不连接支付服务。**

## 当前可运行版本

Django 5.2 / MySQL 8.4（InnoDB、READ COMMITTED）/ React 19 / Vite / TanStack Query / OpenLayers。Gemini 用于资料提取，所有业务约束由后端与数据库执行。七类真实车型已经通过原厂高度证据校验；完整课程交付的进度见 [STATUS.md](docs/STATUS.md)。

## 本地启动

需要 Docker（macOS 可用 OrbStack）、Python 3.12、uv、Node/npm、MySQL 开发头文件以及 Poppler `pdftotext`。Python/npm 版本由锁文件固定依赖。MySQL 服务独立绑定 `127.0.0.1:3308`，不会复用本机其他 MySQL 实例。

```sh
cd hk-smart-parking
cp .env.example .env
# 将 DJANGO_SECRET_KEY 换成随机字符串；Gemini key 保存在外部文件。
# GEMINI_API_KEY_FILE=../key 或设置 GEMINI_API_KEY 环境变量。
docker compose up -d --wait
uv sync --frozen
uv run python backend/manage.py migrate
cd frontend
npm ci
cd ..
```

macOS 如果 mysqlclient 编译找不到库，可使用 `scripts/bootstrap-macos.sh`，它通过 `brew --prefix mysql` 获取头文件和链接参数。Linux 通常需要 `default-libmysqlclient-dev`、`pkg-config`、`python3-dev`。

先导入车辆和真实停车资料（产生 Gemini 调用费用）：

```sh
uv run python backend/manage.py import_vehicles
uv run python backend/manage.py sync_parking --park-id tdc6p11 --park-id tdc6p8 --park-id tdc6p9 --park-id tdc72p1 --park-id tdcp10
# 不带 --park-id 可进行完整数据导入；首次可能较慢，结果会缓存。
```

分别打开终端启动：

```sh
uv run python backend/manage.py runserver 127.0.0.1:8000
```

```sh
cd frontend
npm run dev
```

```sh
uv run python backend/manage.py run_scheduler
```

访问 <http://127.0.0.1:5173>。注册只需昵称；这是受控课堂环境的登录方式。新玩家获 10,000 金币及随机一个经营权，不能在自己的车场停车。可先购 Toyota Camry HEV，再选择其他人的或无主的 P 类车场。外部空位超过 300 秒未更新时不能新停车；刷新不会伪造来源时间。

调度器含三个独立 worker，分别处理预约（5 秒）、空位（60 秒）、基础资料（3600 秒），每类通过 MySQL advisory lock 选主。也可分进程运行 `--job reservations`、`--job vacancy`、`--job basic`。`--once` 只执行一轮；`--no-sync` 只执行预约任务。关闭网页不会结束游戏。

## 验证

```sh
uv run pytest -q --junitxml=docs/evidence/tests.xml
uv run ruff check backend tests
uv run python backend/manage.py check
uv run python backend/manage.py makemigrations --check --dry-run
cd frontend
npm run build
```

测试真实连接独立的 `test_hk_parking` MySQL 数据库，**仅在测试库**构造可控车场/车型与时间。并发测试使用多连接同时竞争最后一个车位和经营权。模拟数据不进入正式数据源，不作为真实政府空位展示。

## 数据与规则

- 车辆种子清单：`data/vehicles/candidates.json`；每类高度证据：`data/vehicles/*-evidence.json`。车型版本变化会创建新记录，原车继续引用旧规格。
- 原始来源、LLM 结果、规则版本、政府空位快照、本地预约与停车分别存储；原始下载保存在 `data/raw`（不提交大文件）。
- LLM ERROR 保留既有规则；确定无可支持收费规则则清退。来源明确 CLOSED 的清退不依赖 LLM 成功。
- 600 秒以内免费；601 秒开始按**完整停留时长**进位计费。每个小时块在起点选择香港时区费率。金币使用 1/100 最小单位，结算允许余额负数。
- 每个写请求带 Idempotency-Key；同一键和内容返回原结果，同键不同内容返回 409。扣款、收益、订单与幂等结果在同一事务提交。
- 初次导入的实际车场覆盖取决于备注和政府实时源。七类车型可购买不代表七类都存在当前可操作车位。

## 文档

[逐项验收](docs/ACCEPTANCE.md) · [复现与版本](docs/REPRODUCIBILITY.md) · [实施计划](PLAN.md) · [设计决策](docs/decisions.md) · [接口](docs/API.md) · [数据库](docs/DATABASE.md) · [来源及许可](docs/SOURCES.md) · [进度与证据](docs/STATUS.md) · [完整来源覆盖](docs/SOURCE_COVERAGE.md)

## 数据署名

停车数据：香港特别行政区政府运输署 / DATA.GOV.HK。地图：Map from Lands Department / CSDI Portal，页面显示地政总署标志。OpenLayers 使用 BSD-2-Clause 许可。车辆数据引用厂家或代理公开规格；不打包其宣传图片。详情见来源文档。

密钥、`.env`、数据库卷、会话 cookie、完整原始资料均不得提交仓库。示例数据库密码仅用于绑定回环地址的本地课堂环境。

## 容器方式交付

项目还提供后端、前端及调度器的容器定义。先在 `.env` 设置随机 `DJANGO_SECRET_KEY` 和外部 `GEMINI_API_KEY_FILE` 路径，再运行：

```sh
docker compose -f compose.yaml -f compose.app.yaml up --build -d
```

页面为 `http://127.0.0.1:8080`，Gemini 密钥以只读 secret 挂载，不进入镜像。正式运行此调度器前停止本地调度进程，避免不同环境同时执行。初次无数据时可用 `docker compose -f compose.yaml -f compose.app.yaml exec api python backend/manage.py import_vehicles` 及 `sync_parking` 导入。后端与前端镜像已实际构建，8080 页面及 MySQL 健康检查通过；详细验证见 STATUS.md。

## 目录与可重复实验

- `backend/parking/models.py`、`migrations/`：21 张业务表及数据库约束。
- `services.py`、`locking.py`、`rules.py`：业务事务、资源锁和确定性计费。
- `sync.py`、`extraction.py`、`catalog.py`：政府数据、Gemini 候选校验和车型版本。
- `management/commands/`：导入、三类调度作业及查询实验。
- `frontend/src/`：六个业务页面、地图、请求与状态展示。
- `tests/`：独立 MySQL 测试库中的边界、并发与故障注入验收。
- `docs/evidence/`：原始验证输出与真实浏览器截图。
- `docs/report/`、`docs/video/`：可编辑报告、PDF、九分钟技术视频及脚本。

```sh
# 5 万行临时表查询实验；不修改正式业务账本
uv run python backend/manage.py benchmark_queries --output docs/evidence/query-benchmark.json
# 只读检查真实账本一致性
uv run python scripts/verify_ledger.py
# 完整导入可使用两个 worker；相同输入复用候选，错误不作为成功缓存
uv run python backend/manage.py sync_parking --workers 2
# 厂家规格变化后重新采集并发布新版本
uv run python backend/manage.py import_vehicles --force
```

真实最后一位并发验收可通过 `uv run python scripts/live_capacity_demo.py --run` 重复。它会创建临时模拟玩家与车辆，通过普通 HTTP 请求占用容量、竞争最后一位，再正常结算和退出；需要足够的可经营车场及新鲜准确空位，不能用于负载压测。

报告可编辑稿为 `docs/report/report.md`，PDF 为 `docs/report/XXXX-report-draft.pdf`。视频在本地 `docs/video/parking-technical-demo-draft.mp4`，不随 Git 上传；生成方法见 `scripts/build_video.py`，需要 ReportLab、Poppler、FFmpeg 和 macOS Tingting 中文语音。真实团队信息与线上交付链接尚待补齐。

本地交付包 `deliverables/hk-smart-parking.zip` 包含已提交源码、报告 PDF 和 9 分钟视频，并在 VERSION.txt 标明提交版本。它不包含密钥、.env、数据库卷或依赖缓存。
