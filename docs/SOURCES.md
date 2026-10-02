# 数据来源与许可

核查日期：2026-10-02。完整网页/CSV/PDF 保存在本地 `data/raw`，数据库 RawImport 保存提取文本与 SHA-256；仓库保留少量证据及来源链接。

## 政府来源

- [运输署实时停车位数据说明](https://data.gov.hk/en-data/dataset/hk-td-tis_5-real-time-parking-vacancy-data)。基本资料与空位分别请求 `resource.data.one.gov.hk/td/carpark/basic_info_all.json`、`vacancy_all.json`。实测源含 554 个车场。该数量是下载快照事实，不是已发布可操作车场数。
- [停车字段规范 v1.9，2026 年 4 月](https://static.data.gov.hk/td/parking-vacancy/dataspec/TD_Parking_Vacancy_Data_Specification.pdf)：2026-10-02 核对原文，基本信息、车型类别、A/B/C 空位与来源更新时间分别处理。
- [首次登记车辆数据入口](https://data.gov.hk/en-data/dataset/hk-td-wcms_11-first-reg-vehicle)：本轮网页读取失败；实际使用的下列 CSV 和采集证据已保存，不将目录网页失败记为 CSV 无法访问。
- [2026 年 3 月首次登记车辆 CSV](https://www.td.gov.hk/datagovhk_td/first-reg-vehicle/resources/en/particulars_of_first_registered_vehicle_mar_2026_eng.csv)：用于核对车型命名和车辆类别，不包含车辆高度。该月不能找到所有具体版本时，以厂商版本明确标识，不虚构登记记录。
- [CSDI Topographic Map API](https://tools.csdi.gov.hk/csdi-webpage/apidoc/TopographicMapAPI)。地图注明 Map from Lands Department，显示地政总署标志及 CSDI Portal 链接。

## 车辆来源

| 类别 | 具体版本 | 高度 mm | 来源及适用边界 |
|---|---|---:|---|
| P | Toyota Camry HEV 香港 E-CVT | 1455 | [Toyota HK](https://www.toyota.com.hk/en/our-vehicles/camry) |
| M | Honda PCX160 香港 2025YM | 1125 | [Honda HK](https://www.honda-hk.com/product/pcx160)，使用整车高度，不用座高 |
| L | Toyota HIACE Luxury Automatic 香港 | 1990 | [Toyota HK](https://www.toyota.com.hk/en/our-vehicles/hiace) |
| H | Isuzu CYH52TXZ-7S-VI-C 30 吨原厂车架 | 3075 | [Isuzu HK 规格](https://www.isuzu.com.hk/uploads/series/3/product/10/6a387101-6278-43c2-84ef-d6a0cb382224.pdf)，未加装货箱；不能推断改装后高度 |
| T | Isuzu EXZ52KZ-16S-VI-C 拖头 | 3020 | [Isuzu HK 规格](https://www.isuzu.com.hk/uploads/series/4/product/12/4aa9361b-8249-473a-a74b-4c0e7afc3acc.pdf)，未接挂车；不是满载货柜组合高度 |
| B | Toyota Coaster public light bus automatic 香港 | 2703 | [Toyota HK](https://www.toyota.com.hk/en/our-vehicles/coaster)，不能套用普通长轴版本的 2635 mm |
| C | Mercedes-Benz Tourismo M/2 欧洲规格 | 3680 | [厂家规格](https://www.mercedes-benz-bus.com/gb/en/models/tourismo-rhd/facts-tourismo-rhd.pdf)，并非声称已核实香港该月登记或在售 |

车型售价、回收价完全为课堂模拟参数，不是真实售价。七类种子可购买；实际可停车车型由真实车场规则和实时空位决定。

## 软件与 AI

Django（BSD-3-Clause）、React（MIT）、Vite（MIT）、TanStack Query（MIT）、OpenLayers（BSD-2-Clause）、Pydantic（MIT）、MySQL Community Server（GPL-2.0）。具体安装版本见 uv.lock 和 package-lock.json；分发时保留依赖原有许可。

Gemini 只生成结构化候选；程序验证字段范围、逐字证据、费率覆盖和车型高度再发布。仍存在语义解析误差可能，页面明确为课堂模拟且未经营运商确认。代码与文档由开发者借助 AI 编写；组员贡献表应如实记录，不把 AI 生成过程冒充个人独立完成。

首批 H 候选 FVR34 16 吨与政府 MGV 分类存在歧义，已停止新购；替换为政府 HGV 记录及厂家 30 吨规格均明确的 CYH52TXZ-7S-VI-C。原提取与车型记录保留，不删除审计证据。

## 使用条款复核（2026-10-02）

已重新读取 [DATA.GOV.HK 使用条款](https://data.gov.hk/en/terms-and-conditions) 和 [CSDI 使用条款](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC)。条款允许在其条件下使用及再分发数据，要求注明政府及相关机构来源和知识产权；不保证数据准确、及时或持续提供。仓库、地图和报告保留来源与署名，不能将政府资料描述为本项目原创，也不暗示政府认可模拟预约。第三方厂家资料另外保留对应来源，不由政府开放数据条款代为授权。

PRD 原地图文档地址为 [portal.csdi.gov.hk](https://portal.csdi.gov.hk/csdi-webpage/apidoc/TopographicMapAPI)，本项目记录的 tools.csdi.gov.hk 文档地址也可读取。基本资料和空位的实际下载、时间及哈希存于 RawImport；公开覆盖快照见 evidence/source-coverage.json。重新发布前应复核这些条款是否更新。
