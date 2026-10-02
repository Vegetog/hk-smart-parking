# 数据来源与许可

核查日期：2026-10-02。完整网页/CSV/PDF 保存在本地 `data/raw`，数据库 RawImport 保存提取文本与 SHA-256；仓库保留少量证据及来源链接。

## 政府来源

- [运输署实时停车位数据说明](https://data.gov.hk/en-data/dataset/hk-td-tis_5-real-time-parking-vacancy-data)。基本资料与空位分别请求 `resource.data.one.gov.hk/td/carpark/basic_info_all.json`、`vacancy_all.json`。实测源含 554 个车场。该数量是下载快照事实，不是已发布可操作车场数。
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
