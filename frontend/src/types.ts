export interface Player {
  id: number;
  nickname: string;
  balance_minor: number;
  balance: string;
}
export interface Occupancy {
  external: number;
  active: number;
  holds: number;
  effective: number | null;
  direct_capacity: number;
  fresh: boolean;
  exact: boolean;
}
export interface RateRule {
  id: number;
  weekdays: number[];
  start_minute: number;
  end_minute: number;
  hourly_hkd: string;
  evidence_quote: string;
}
export interface Availability {
  id: number;
  type_code: string;
  vacancy_type: string;
  is_playable: boolean;
  height_mm: number | null;
  height_basis: string;
  operator_updated_at: string | null;
  received_at: string | null;
  hourly_min: string | null;
  hourly_max: string | null;
  occupancy: Occupancy;
  can_operate: boolean;
  opening_rules?: unknown[];
  rate_rules?: RateRule[];
  rate_version?: number | null;
}
export interface Park {
  id: string;
  name: string;
  name_en: string;
  district: string;
  address: string;
  latitude: number;
  longitude: number;
  opening_status: string;
  owner: Pick<Player, "id" | "nickname"> | null;
  availability: Availability[];
  source_url: string;
  remarks?: Record<string, string>;
}
export interface VehicleModel {
  id: number;
  type_code: string;
  brand: string;
  name: string;
  variant: string;
  height_mm: number;
  price_minor: number;
  price: string;
  recycle_minor: number;
  recycle_value: string;
  source_url: string;
  evidence: string;
  extracted_at: string;
}
export interface Vehicle {
  id: number;
  status: string;
  model: VehicleModel;
}
export interface Charge {
  id: number;
  session_id: number;
  duration_seconds: number;
  free: boolean;
  billed_hours: number;
  total_minor: number;
  total: string;
  settled_at: string;
  lines: {
    hour_index: number;
    block_start_at: string;
    amount: string;
    rate_rule_id: number;
  }[];
}
export interface Session {
  id: number;
  vehicle_id: number;
  park_id: string;
  park_name: string;
  status: string;
  started_at: string;
  ended_at: string | null;
  end_reason: string;
  reservation_id: number | null;
  charge: Charge | null;
}
export interface Reservation {
  id: number;
  vehicle_id: number;
  park_name: string;
  start_at: string;
  end_at: string;
  status: string;
  failure_reason: string;
}
export interface Claim {
  id: number;
  park: Park;
  income: string;
  income_minor: number;
  active_sessions: number;
}
export interface Transaction {
  id: number;
  type: string;
  amount_minor: number;
  amount: string;
  balance_after: string;
  reference: string;
  correlation_id: string;
  created_at: string;
}
export interface Wallet {
  player: Player;
  transactions: Transaction[];
}
export interface List<T> {
  results: T[];
}
export interface ParkList extends List<Park> {
  total: number;
  offset: number;
  limit: number;
  districts: string[];
}
export interface Bootstrap {
  csrfToken: string;
  player: Player | null;
  vehicle_types: Record<string, string>;
  simulation: boolean;
}
export type Perform = (
  url: string,
  data?: Record<string, unknown>,
) => Promise<unknown>;
