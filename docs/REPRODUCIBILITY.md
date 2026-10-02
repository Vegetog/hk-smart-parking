# 复现与版本记录

测试结果见 `evidence/tests.xml`，运行环境见 `evidence/runtime-environment.json`。交付 ZIP 的 `VERSION.txt` 和旁边的 manifest 指向最终 Git 提交及归档校验值；源码通过该提交固定，依赖通过 uv.lock/package-lock.json 固定。

## 正确性

```sh
uv sync
docker compose up -d db
.venv/bin/python backend/manage.py migrate
.venv/bin/pytest -q --junitxml=docs/evidence/tests.xml
.venv/bin/python backend/manage.py makemigrations --check --dry-run
.venv/bin/ruff check backend tests
```

测试创建独立 `test_hk_parking`，不在演示数据库里制造故障或加速时间。默认本地开发用户已有测试库创建权限，见 scripts/mysql-init.sql。数据库必须使用 MySQL；测试会断言实际厂商与隔离级别。

## 查询实验

```sh
.venv/bin/python backend/manage.py benchmark_queries --rows 50000 --output docs/evidence/query-benchmark-rerun.json
```

原始测量由初始提交 a6250fff11864d1e4cd50aebfbe7286f5c9eb9b9 中的命令实现产生；本轮未修改该实验实现，也未用新数据覆盖旧测量。相同 50,000 行合成数据、seed=5003、1,000 个均匀抽取玩家、player_id=42、LIMIT 50；每阶段预热一次、重复 30 次，保留原始样本和 EXPLAIN JSON。数据仅存在当前数据库连接的临时表，结束即删除。索引前后返回 ID 完全一致。

MySQL 8.4.11、READ COMMITTED；宿主 macOS arm64，Python 3.12.14。容器和宿主共享硬件，SQL 测量是热缓存结果。`api-benchmark.json` 是当时 5 车场、回环地址、顺序 30 次请求的结果；完整导入为 47 车场后，不把旧测量解释为新数据规模下的延迟。

## 本地容器与空库证明

```sh
docker compose -f compose.yaml -f compose.app.yaml up -d --build
```

按 README 提供随机 DJANGO_SECRET_KEY 与外部 Gemini 密钥文件；页面地址 http://127.0.0.1:8080。只读 secret 挂载密钥，镜像和交付包不包含密钥。新导入会访问真实政府/厂家来源并调用 Gemini，因此外部数据变化、网络和模型响应会影响结果。

`clean-database.json` 保存同一台机器上另建空数据库、迁移、重新真实导入、两玩家注册及停车结算的证据。该验证库已移除，演示库保留。它不能代替另一位成员在不同机器上的复核。

## 文档生成

```sh
.venv/bin/python scripts/export_dictionary.py
python scripts/build_report.py
python scripts/build_video.py
```

报告/视频脚本需 ReportLab、Arial Unicode 字体；视频还需 macOS Tingting 语音、pdftoppm、ffmpeg 和 ffprobe。这些是作者机器上的材料生成依赖，不是网站运行依赖。可编辑 Markdown、已生成 PDF 和视频草稿随交付提供；其他系统可以改用当地中文字体和组员配音。
