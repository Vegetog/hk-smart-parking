# Data sources and attribution

The Hong Kong Transport Department publishes [parking and vacancy data](https://data.gov.hk/en-data/dataset/hk-td-tis_5-real-time-parking-vacancy-data). ParkLab reads the separate basic information and vacancy feeds. The [field specification](https://static.data.gov.hk/td/parking-vacancy/dataspec/TD_Parking_Vacancy_Data_Specification.pdf) defines the vehicle categories, vacancy types and source timestamps.

Map from Lands Department. The web map uses the [CSDI Topographic Map API](https://tools.csdi.gov.hk/csdi-webpage/apidoc/TopographicMapAPI). See the [DATA.GOV.HK terms](https://data.gov.hk/en/terms-and-conditions) and [CSDI terms](https://portal.csdi.gov.hk/csdi-webpage/doc/TNC) for attribution and reuse conditions.

The [March 2026 first-registration dataset](https://www.td.gov.hk/datagovhk_td/first-reg-vehicle/resources/en/particulars_of_first_registered_vehicle_mar_2026_eng.csv) supplies vehicle names and classes. Each [catalogue candidate](../data/vehicles/candidates.json) identifies its manufacturer source, exact variant and reviewed height. The evidence files beside it record source hashes and excerpts. The heavy chassis height excludes a cargo body and the tractor height excludes a trailer. Simulated purchase and recycling prices are configured separately.

Gemini extracts candidate facts. Before publication the backend checks literal source excerpts, numeric limits and tariff coverage. The database retains raw imports and extraction decisions. Dependency license notices are in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md).
