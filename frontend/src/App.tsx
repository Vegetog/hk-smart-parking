import {
  useEffect,
  useState,
  useDeferredValue,
  useRef,
  lazy,
  Suspense,
} from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { get, post, setCSRF } from "./api";
import type {
  Player,
  Park,
  ParkList,
  Bootstrap,
  Vehicle,
  VehicleModel,
  List,
  Session,
  Reservation,
  Claim,
  Wallet,
  Perform,
} from "./types";
const ParkingMap = lazy(() => import("./ParkingMap"));
const EMPTY_PARKS: Park[] = [];
const TYPES: Record<string, string> = {
  P: "私家車",
  M: "電單車",
  L: "輕型貨車",
  H: "重型貨車",
  C: "旅遊巴",
  T: "貨櫃車",
  B: "小巴",
};
const NAV = [
  ["explore", "探索地圖", "◎"],
  ["garage", "我的車庫", "▱"],
  ["parking", "停車記錄", "P"],
  ["reservations", "我的預約", "▦"],
  ["claims", "經營車場", "⌂"],
  ["wallet", "金币錢包", "◈"],
];
const fmt = (value: string | null) =>
  value
    ? new Date(value).toLocaleString("zh-HK", {
        timeZone: "Asia/Hong_Kong",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false,
      })
    : "未有資料";
const stateName = (value: string) =>
  (
    ({
      ACTIVE: "進行中",
      COMPLETED: "已完成",
      SCHEDULED: "待開始",
      CANCELLED: "已取消",
      CANCELLED_BY_SYSTEM: "系統取消",
      CANCELLED_BY_PLAYER_EXIT: "已結束遊戲",
      FAILED_NO_CAPACITY: "開始時已滿位",
      FAILED_DATA_STALE: "資料已過期",
      FAILED_BALANCE: "餘額不足",
      FAILED_INCOMPATIBLE: "條件已改變",
      FAILED_MISSED: "已錯過時段",
    }) as Record<string, string>
  )[value] || value;

function Empty({ text }: { text: string }) {
  return (
    <div className="empty">
      <span>○</span>
      <p>{text}</p>
    </div>
  );
}
function ErrorText({ error }: { error: Error | null }) {
  return error ? (
    <p className="inline-error" role="alert">
      {error.message}
    </p>
  ) : null;
}
function Notice() {
  return (
    <p className="notice">
      此為課堂模擬，並非官方停車或預約服務。金币與經營權只存在於本系統。費率及限高由
      AI 自動提取，未經人工或營運商確認；統一 10
      分鐘免費為模擬規則，節假日模擬费用可能與實際收费不同。
    </p>
  );
}

export default function App() {
  const [page, setPage] = useState("explore");
  const [authOpen, setAuthOpen] = useState(true);
  const [message, setMessage] = useState("");
  const qc = useQueryClient();
  const bootstrap = useQuery({
    queryKey: ["bootstrap"],
    queryFn: () => get<Bootstrap>("/bootstrap"),
    refetchInterval: 15000,
  });
  const player = bootstrap.data?.player || null;
  useEffect(() => {
    if (bootstrap.data) setCSRF(bootstrap.data.csrfToken);
  }, [bootstrap.data]);
  const mutation = useMutation({
    mutationFn: ({
      url,
      data,
    }: {
      url: string;
      data: Record<string, unknown>;
    }) => post(url, data),
    onSuccess: async () => {
      setMessage("操作已完成，資料已更新");
      await qc.invalidateQueries();
    },
    onError: (e: Error) => setMessage(e.message),
  });
  const perform: Perform = async (url, data = {}) => {
    if (!player && !["/players", "/sessions"].includes(url)) {
      setAuthOpen(true);
      throw new Error("請先登入");
    }
    return mutation.mutateAsync({ url, data });
  };
  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(() => setMessage(""), 6500);
    return () => clearTimeout(timer);
  }, [message]);
  const navigate = (next: string) => {
    setPage(next);
    if (next !== "explore" && !player) setAuthOpen(true);
  };
  return (
    <div className="app-shell">
      <header className="topbar">
        <a
          className="brand"
          href="#"
          onClick={(e) => {
            e.preventDefault();
            setPage("explore");
          }}
        >
          <span className="brand-mark">
            P<span>↗</span>
          </span>
          <div>
            <b>泊嶼</b>
            <small>HONG KONG PARKING LAB</small>
          </div>
        </a>
        <span className="course-pill">
          DSC5003 <i /> 課堂模擬
        </span>
        <div className="account">
          {player ? (
            <>
              <span className="wallet-mini">
                ◈{" "}
                <b>
                  {Number(player.balance).toLocaleString("zh-HK", {
                    minimumFractionDigits: 2,
                  })}
                </b>
                <small>金币</small>
              </span>
              <button
                className="avatar"
                onClick={() => setPage("wallet")}
                title={player.nickname}
              >
                {player.nickname.slice(0, 1)}
              </button>
              <span>{player.nickname}</span>
            </>
          ) : (
            <button className="primary" onClick={() => setAuthOpen(true)}>
              開始探索 ↗
            </button>
          )}
        </div>
      </header>
      <div className="shell">
        <aside className="sidebar">
          <p className="eyebrow">你的城市實驗室</p>
          <nav>
            {NAV.map(([id, label, icon]) => (
              <button
                key={id}
                className={page === id ? "nav-item selected" : "nav-item"}
                aria-current={page === id ? "page" : undefined}
                onClick={() => navigate(id)}
              >
                <span>{icon}</span>
                {label}
                {page === id ? <i /> : null}
              </button>
            ))}
          </nav>
          <div className="sidebar-bottom">
            <span className="signal" /> 真實資料 · 模擬體驗
            <p>政府空位與本地停車分開記錄。每一次操作，都留下可追溯的歷史。</p>
            <a
              href="https://data.gov.hk/en-data/dataset/hk-td-tis_5-real-time-parking-vacancy-data"
              target="_blank"
              rel="noreferrer"
            >
              了解資料來源 ↗
            </a>
          </div>
        </aside>
        <main>
          <div className="page-heading">
            <div>
              <p className="eyebrow">HONG KONG / 停泊觀察</p>
              <h1>{NAV.find((x) => x[0] === page)?.[1]}</h1>
              <p>
                {page === "explore"
                  ? "看看城市的空位，規劃下一次停泊。"
                  : "你的每次選擇，都有清楚的記錄。"}
              </p>
            </div>
            <div className="live-tag">
              <span className="signal" /> 即時來源 · 本地模擬
            </div>
          </div>
          <ErrorText error={bootstrap.error} />
          {page === "explore" ? (
            <Explore
              player={player}
              perform={perform}
              busy={mutation.isPending}
            />
          ) : !player ? (
            <Empty text="使用暱稱登入，即可查看你的車輛、停車與金币記錄。" />
          ) : page === "garage" ? (
            <Garage perform={perform} busy={mutation.isPending} />
          ) : page === "parking" ? (
            <ParkingHistory perform={perform} busy={mutation.isPending} />
          ) : page === "reservations" ? (
            <Bookings perform={perform} busy={mutation.isPending} />
          ) : page === "claims" ? (
            <Claims />
          ) : (
            <WalletPage perform={perform} busy={mutation.isPending} />
          )}
          <footer>
            <Notice />
            <span>
              資料來源：香港特區政府運輸署 / DATA.GOV.HK · 地圖：地政總署 / CSDI
              Portal
            </span>
          </footer>
        </main>
      </div>
      {message ? (
        <div className="toast" role="status">
          <span>{message}</span>
          <button aria-label="關閉通知" onClick={() => setMessage("")}>
            ×
          </button>
        </div>
      ) : null}
      {authOpen && bootstrap.isSuccess && !player ? (
        <AuthModal
          perform={perform}
          busy={mutation.isPending}
          close={() => setAuthOpen(false)}
        />
      ) : null}
    </div>
  );
}

function AuthModal({
  perform,
  busy,
  close,
}: {
  perform: Perform;
  busy: boolean;
  close: () => void;
}) {
  const [register, setRegister] = useState(true),
    [nickname, setNickname] = useState(""),
    [error, setError] = useState("");
  const dialog = useRef<HTMLElement>(null);
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    const handle = (event: KeyboardEvent) => {
      if (event.key === "Escape") close();
      if (event.key !== "Tab") return;
      const elements = Array.from(
        dialog.current?.querySelectorAll<HTMLElement>(
          "button:not(:disabled),input:not(:disabled),a[href]",
        ) || [],
      );
      const first = elements[0],
        last = elements[elements.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last?.focus();
      }
      if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first?.focus();
      }
    };
    document.addEventListener("keydown", handle);
    return () => {
      document.removeEventListener("keydown", handle);
      previous?.focus();
    };
  }, [close]);
  return (
    <div className="scrim">
      <section
        ref={dialog}
        className="auth-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="auth-title"
      >
        <button className="close" aria-label="先瀏覽地圖" onClick={close}>
          ×
        </button>
        <div className="modal-symbol">P↗</div>
        <p className="eyebrow">一段新的城市旅程</p>
        <h2 id="auth-title">
          {register ? "選一個暱稱，開始停泊。" : "歡迎回來。"}
        </h2>
        <p>
          只需暱稱，無需密碼。此登入方式只適用於受控課堂演示，請勿輸入真實個人資料。
        </p>
        <div className="segmented">
          <button
            className={register ? "active" : ""}
            onClick={() => setRegister(true)}
          >
            建立玩家
          </button>
          <button
            className={!register ? "active" : ""}
            onClick={() => setRegister(false)}
          >
            已有暱稱
          </button>
        </div>
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            setError("");
            try {
              await perform(register ? "/players" : "/sessions", { nickname });
              close();
            } catch (e) {
              setError((e as Error).message);
            }
          }}
        >
          <label>
            你的暱稱
            <input
              autoFocus
              maxLength={40}
              value={nickname}
              onChange={(e) => setNickname(e.target.value)}
              placeholder="例如：海港漫遊者"
              required
            />
          </label>
          {register ? (
            <p className="grant-note">
              ◈ 初始 10,000 金币 + 1 個隨機模擬經營權
            </p>
          ) : null}
          {error ? (
            <p className="inline-error" role="alert">
              {error}
            </p>
          ) : null}
          <button className="primary full" disabled={busy || !nickname.trim()}>
            {busy ? "正在處理…" : register ? "建立玩家 →" : "繼續旅程 →"}
          </button>
        </form>
        <button className="text-button" onClick={close}>
          先看看地圖
        </button>
      </section>
    </div>
  );
}

function Explore({
  player,
  perform,
  busy,
}: {
  player: Player | null;
  perform: Perform;
  busy: boolean;
}) {
  const [search, setSearch] = useState(""),
    [type, setType] = useState(""),
    [district, setDistrict] = useState(""),
    [onlyAvailable, setOnlyAvailable] = useState(false),
    [selected, setSelected] = useState<string | null>(null),
    [height, setHeight] = useState(""),
    [price, setPrice] = useState("");
  const [offset, setOffset] = useState(0);
  useEffect(() => {
    setOffset(0);
  }, [search, type, district, onlyAvailable, height, price]);
  const deferred = useDeferredValue(search);
  const params = new URLSearchParams({
    q: deferred,
    type,
    district,
    available: onlyAvailable ? "1" : "0",
    limit: "100",
    offset: String(offset),
  });
  if (height) params.set("height_mm", height);
  if (price) params.set("max_price", price);
  const parks = useQuery({
    queryKey: ["lots", params.toString()],
    queryFn: () => get<ParkList>(`/parking-lots?${params}`),
    refetchInterval: 30000,
  });
  const rows = parks.data?.results || EMPTY_PARKS;
  return (
    <>
      <div className="filterbar">
        <label className="search-field">
          <span>⌕</span>
          <input
            aria-label="搜尋停車場"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="搜尋停車場名稱…"
          />
        </label>
        <select
          aria-label="車輛類別"
          value={type}
          onChange={(e) => setType(e.target.value)}
        >
          <option value="">所有車型</option>
          {Object.entries(TYPES).map(([k, v]) => (
            <option key={k} value={k}>
              {k} · {v}
            </option>
          ))}
        </select>
        <select
          aria-label="地區"
          value={district}
          onChange={(e) => setDistrict(e.target.value)}
        >
          <option value="">所有地區</option>
          {parks.data?.districts.map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <input
          className="compact"
          aria-label="車高毫米"
          type="number"
          min="0"
          value={height}
          onChange={(e) => setHeight(e.target.value)}
          placeholder="車高 mm"
        />
        <input
          className="compact"
          aria-label="最高小時費率"
          type="number"
          min="0"
          value={price}
          onChange={(e) => setPrice(e.target.value)}
          placeholder="最高 $/h"
        />
        <label className="check">
          <input
            type="checkbox"
            checked={onlyAvailable}
            onChange={(e) => setOnlyAvailable(e.target.checked)}
          />
          只看可操作
        </label>
      </div>
      <ErrorText error={parks.error} />
      <div className="explore-layout">
        <section className="park-results">
          <div className="list-heading">
            <span>
              找到 <b>{parks.data?.total || 0}</b> 個停車場
            </span>
            <small>已通過收費解析</small>
          </div>
          {parks.isPending ? (
            <Empty text="正在載入停車場…" />
          ) : !rows.length ? (
            <Empty text="目前沒有符合條件的車場。調整篩選或稍後再試。" />
          ) : (
            rows.map((p) => {
              const a =
                p.availability.find((x) => !type || x.type_code === type) ||
                p.availability[0];
              return (
                <button
                  key={p.id}
                  className={`park-card ${selected === p.id ? "active" : ""}`}
                  onClick={() => setSelected(p.id)}
                >
                  <div className="park-card-top">
                    <span className="district-label">{p.district}</span>
                    <span
                      className={`availability-tag ${a?.can_operate ? "" : "muted"}`}
                    >
                      {a?.can_operate
                        ? "● 可操作"
                        : !a?.occupancy.fresh
                          ? "資料待更新"
                          : "暫不可操作"}
                    </span>
                  </div>
                  <h3>{p.name}</h3>
                  <p>{p.address}</p>
                  <div className="park-card-bottom">
                    <div>
                      <b>{a?.occupancy.exact ? a.occupancy.effective : "—"}</b>
                      <span>有效空位</span>
                    </div>
                    <div>
                      <b>{a?.hourly_min ? `$${a.hourly_min}` : "—"}</b>
                      <span>起 / 小時</span>
                    </div>
                    <span className="arrow">↗</span>
                  </div>
                </button>
              );
            })
          )}
          {(parks.data?.total || 0) > 100 ? (
            <div className="pagination">
              <button
                className="secondary"
                disabled={!offset}
                onClick={() => setOffset(Math.max(0, offset - 100))}
              >
                上一頁
              </button>
              <span>
                {offset + 1} - {Math.min(offset + 100, parks.data?.total || 0)}
              </span>
              <button
                className="secondary"
                disabled={offset + 100 >= (parks.data?.total || 0)}
                onClick={() => setOffset(offset + 100)}
              >
                下一頁
              </button>
            </div>
          ) : null}
        </section>
        <div className="map-area">
          <Suspense fallback={<Empty text="正在準備地圖…" />}>
            <ParkingMap
              parks={rows}
              selected={selected}
              onSelect={setSelected}
            />
          </Suspense>
          {selected ? (
            <ParkDetail
              id={selected}
              player={player}
              perform={perform}
              busy={busy}
              close={() => setSelected(null)}
            />
          ) : (
            <div className="map-caption">
              <span>01 / EXPLORE</span>
              <h2>在城市裡，找到你的下一站。</h2>
              <p>點選地圖標記或左側車場，查看收費與空位。</p>
            </div>
          )}
        </div>
      </div>
    </>
  );
}

function ParkDetail({
  id,
  player,
  perform,
  busy,
  close,
}: {
  id: string;
  player: Player | null;
  perform: Perform;
  busy: boolean;
  close: () => void;
}) {
  const park = useQuery({
    queryKey: ["lot", id],
    queryFn: () => get<Park>(`/parking-lots/${id}`),
    refetchInterval: 30000,
  });
  const vehicles = useQuery({
    queryKey: ["vehicles"],
    queryFn: () => get<List<Vehicle>>("/my/vehicles"),
    enabled: !!player,
  });
  const [vehicleId, setVehicleId] = useState(""),
    [booking, setBooking] = useState(false),
    [start, setStart] = useState(""),
    [end, setEnd] = useState("");
  const vehicle = vehicles.data?.results.find(
    (v) => String(v.id) === vehicleId,
  );
  const availability =
    park.data?.availability.find(
      (a) => a.type_code === (vehicle?.model.type_code || "P"),
    ) || park.data?.availability[0];
  const act = async () => {
    if (!player) {
      await perform("/parking-sessions");
      return;
    }
    if (!vehicle || !availability) return;
    if (booking)
      await perform("/reservations", {
        vehicle_id: vehicle.id,
        availability_id: availability.id,
        start_at: new Date(start).toISOString(),
        end_at: new Date(end).toISOString(),
      });
    else
      await perform("/parking-sessions", {
        vehicle_id: vehicle.id,
        availability_id: availability.id,
      });
  };
  if (park.isPending)
    return (
      <div className="detail">
        <Empty text="正在載入詳細資料…" />
      </div>
    );
  if (!park.data)
    return (
      <div className="detail">
        <button onClick={close}>關閉</button>
        <ErrorText error={park.error} />
      </div>
    );
  const p = park.data;
  return (
    <section className="detail" aria-label="停車場詳情">
      <button className="close" aria-label="關閉車場詳情" onClick={close}>
        ×
      </button>
      <p className="eyebrow">{p.district} / 車場詳情</p>
      <h2>{p.name}</h2>
      <p className="address">{p.address}</p>
      <div className="owner">
        ⌂ {p.owner ? `模擬經營者：${p.owner.nickname}` : "尚無模擬經營者"}
        {!p.owner ? (
          <button
            disabled={busy}
            onClick={() =>
              void perform(`/parking-lots/${id}/claim`).catch(() => {})
            }
          >
            圈定 · 1,000 金币
          </button>
        ) : null}
      </div>
      <div className="type-strip">
        {p.availability.map((a) => (
          <span key={a.id}>
            {TYPES[a.type_code]} {a.is_playable ? "✓" : "—"}
          </span>
        ))}
      </div>
      {availability ? (
        <>
          <div className="space-metrics">
            <div>
              <strong>
                {availability.occupancy.exact
                  ? availability.occupancy.external
                  : availability.vacancy_type === "B"
                    ? availability.occupancy.external === 1
                      ? "有位"
                      : "無位"
                    : "—"}
              </strong>
              <small>政府空位</small>
            </div>
            <span>−</span>
            <div>
              <strong>
                {availability.occupancy.active + availability.occupancy.holds}
              </strong>
              <small>本地占用</small>
            </div>
            <span>=</span>
            <div>
              <strong>{availability.occupancy.effective ?? "—"}</strong>
              <small>有效空位</small>
            </div>
          </div>
          <p className="small">
            來源更新：{fmt(availability.operator_updated_at)}
            <br />
            本地接收：{fmt(availability.received_at)}
          </p>
          {!availability.occupancy.fresh ? (
            <div className="warning">
              資料已陳舊或缺失，暫不可開始停車或預約。
            </div>
          ) : null}
          <button
            className="text-button"
            disabled={busy}
            onClick={() =>
              void perform(`/parking-lots/${id}/refresh`).catch(() => {})
            }
          >
            ↻ 刷新空位（30 秒冷卻）
          </button>
          <div className="fee-box">
            <span>普通周模擬小時費率</span>
            <strong>
              ${availability.hourly_min || "—"}
              {availability.hourly_max !== availability.hourly_min
                ? ` – $${availability.hourly_max}`
                : ""}
            </strong>
            <p>
              10 分鐘內免費；超過後按完整時長進位至小時。
              <br />
              節假日模擬费用可能與實際收费不同。
            </p>
          </div>
          <p className="small">
            限高：
            {availability.height_basis === "ASSUMED_UNLIMITED"
              ? "按不限高模擬（來源為 0，不代表現實保證）"
              : availability.height_mm
                ? `${availability.height_mm / 1000} 米`
                : "未知"}
          </p>
        </>
      ) : null}
      <label>
        選擇你的車輛
        <select
          value={vehicleId}
          onChange={(e) => setVehicleId(e.target.value)}
        >
          <option value="">請選擇車輛</option>
          {vehicles.data?.results
            .filter((v) => v.status === "ACTIVE")
            .map((v) => (
              <option key={v.id} value={v.id}>
                #{v.id} {v.model.brand} {v.model.name} ·{" "}
                {TYPES[v.model.type_code]}
              </option>
            ))}
        </select>
      </label>
      {player &&
      vehicles.data?.results.filter((v) => v.status === "ACTIVE").length ===
        0 ? (
        <p className="small">先到「我的車庫」購買一部車輛。</p>
      ) : null}
      <div className="segmented">
        <button
          className={!booking ? "active" : ""}
          onClick={() => setBooking(false)}
        >
          現在停車
        </button>
        <button
          className={booking ? "active" : ""}
          onClick={() => setBooking(true)}
        >
          預約時段
        </button>
      </div>
      {booking ? (
        <>
          <label>
            開始時間（本地時區）
            <input
              type="datetime-local"
              required
              value={start}
              onChange={(e) => setStart(e.target.value)}
            />
          </label>
          <label>
            結束時間（本地時區）
            <input
              type="datetime-local"
              required
              value={end}
              onChange={(e) => setEnd(e.target.value)}
            />
          </label>
          <p className="small">
            提前 1 分鐘至 24 小時；時長 5 分鐘至 24
            小時。到時自動開始，仍會重新檢查外部空位。
          </p>
        </>
      ) : null}
      <button
        className="primary full"
        disabled={
          busy ||
          (!!player &&
            (!vehicle ||
              !availability?.can_operate ||
              p.owner?.id === player.id ||
              (booking && (!start || !end))))
        }
        onClick={() => void act().catch(() => {})}
      >
        {!player ? "登入以開始" : booking ? "建立模擬預約 →" : "開始模擬停車 →"}
      </button>
      <p className="small">Simulation only · 不會在現實車場保留車位。</p>
      <details>
        <summary>查看原文收費與來源證據</summary>
        {availability?.rate_rules?.map((r) => (
          <blockquote key={r.id}>{r.evidence_quote}</blockquote>
        ))}
        <p className="source-text">{p.remarks?.tc || p.remarks?.en}</p>
        <a href={p.source_url} target="_blank" rel="noreferrer">
          運輸署原始資料 ↗
        </a>
      </details>
    </section>
  );
}

function Garage({ perform, busy }: { perform: Perform; busy: boolean }) {
  const models = useQuery({
    queryKey: ["models"],
    queryFn: () => get<List<VehicleModel>>("/vehicle-models"),
  });
  const owned = useQuery({
    queryKey: ["vehicles"],
    queryFn: () => get<List<Vehicle>>("/my/vehicles"),
  });
  return (
    <div className="content-page">
      <section>
        <h2>
          我的車輛{" "}
          <small>
            {owned.data?.results.filter((v) => v.status === "ACTIVE").length ||
              0}
          </small>
        </h2>
        <ErrorText error={owned.error} />
        {!owned.data?.results.length ? (
          <Empty text="車庫還是空的。從下方選擇第一部車吧。" />
        ) : (
          <div className="vehicle-grid">
            {owned.data.results.map((v) => (
              <article className="vehicle-card" key={v.id}>
                <div className="vehicle-art">
                  {v.model.type_code === "M" ? "♧" : "▰"}
                  <span>{v.model.type_code}</span>
                </div>
                <p className="eyebrow">
                  #{v.id} · {TYPES[v.model.type_code]}
                </p>
                <h3>
                  {v.model.brand} {v.model.name}
                </h3>
                <p>
                  {v.model.variant} · 高 {v.model.height_mm} mm
                </p>
                <button
                  className="secondary"
                  disabled={busy || v.status !== "ACTIVE"}
                  onClick={() =>
                    void perform(`/vehicles/${v.id}/recycle`).catch(() => {})
                  }
                >
                  {v.status === "ACTIVE"
                    ? `回收 · +${v.model.recycle_value} 金币`
                    : "已回收 · 歷史保留"}
                </button>
              </article>
            ))}
          </div>
        )}
      </section>
      <section>
        <h2>選擇下一部座駕</h2>
        <p className="section-caption">
          每款車輛保留具體版本與高度來源。售價及回收價為模擬設定。
        </p>
        <ErrorText error={models.error} />
        {models.isPending ? (
          <Empty text="正在載入車型…" />
        ) : !models.data?.results.length ? (
          <Empty text="車型資料尚未通過來源校驗，暫時沒有可購買車型。" />
        ) : (
          <div className="vehicle-grid">
            {models.data.results.map((m) => (
              <article className="vehicle-card" key={m.id}>
                <span className="type-label">
                  {m.type_code} · {TYPES[m.type_code]}
                </span>
                <h3>
                  {m.brand} {m.name}
                </h3>
                <p>{m.variant}</p>
                <dl>
                  <dt>車身高度</dt>
                  <dd>{m.height_mm} mm</dd>
                  <dt>回收價值</dt>
                  <dd>{m.recycle_value} 金币</dd>
                </dl>
                <a
                  className="small"
                  href={m.source_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  查看原廠规格 ↗
                </a>
                <button
                  className="primary full"
                  disabled={busy}
                  onClick={() =>
                    void perform("/vehicles", { model_id: m.id }).catch(
                      () => {},
                    )
                  }
                >
                  購買 · {m.price} 金币
                </button>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

function ParkingHistory({
  perform,
  busy,
}: {
  perform: Perform;
  busy: boolean;
}) {
  const query = useQuery({
    queryKey: ["parking"],
    queryFn: () => get<List<Session>>("/my/parking-sessions"),
    refetchInterval: 10000,
  });
  return (
    <div className="content-page">
      <ErrorText error={query.error} />
      {!query.data?.results.length ? (
        <Empty text="還沒有停車記錄。到地圖選擇一個停車場，開始體驗。" />
      ) : (
        query.data.results.map((s) => (
          <article className="record-card" key={s.id}>
            <div>
              <span className={`status ${s.status === "ACTIVE" ? "live" : ""}`}>
                {stateName(s.status)}
              </span>
              <h3>{s.park_name}</h3>
              <p>
                車輛 #{s.vehicle_id} · 停車 #{s.id}
              </p>
              <p className="small">
                開始 {fmt(s.started_at)}
                {s.ended_at ? ` ／ 結束 ${fmt(s.ended_at)}` : ""}
              </p>
            </div>
            {s.status === "ACTIVE" ? (
              <button
                className="primary"
                disabled={busy}
                onClick={() =>
                  void perform(`/parking-sessions/${s.id}/end`).catch(() => {})
                }
              >
                結束並結算
              </button>
            ) : (
              <strong className="fee-total">
                {s.charge?.total || "0.00"} <small>金币</small>
              </strong>
            )}
            {s.charge ? (
              <details className="charge-details">
                <summary>
                  {s.charge.free
                    ? "免費短停"
                    : `${s.charge.billed_hours} 個計費小時`}{" "}
                  · 查看收费明細
                </summary>
                <p>
                  實際時長 {s.charge.duration_seconds} 秒 · 結算{" "}
                  {fmt(s.charge.settled_at)}
                </p>
                {s.charge.lines.map((line) => (
                  <div className="charge-line" key={line.hour_index}>
                    <span>
                      第 {line.hour_index + 1} 小時 · {fmt(line.block_start_at)}
                    </span>
                    <b>{line.amount} 金币</b>
                  </div>
                ))}
              </details>
            ) : null}
          </article>
        ))
      )}
    </div>
  );
}

function Bookings({ perform, busy }: { perform: Perform; busy: boolean }) {
  const query = useQuery({
    queryKey: ["reservations"],
    queryFn: () => get<List<Reservation>>("/my/reservations"),
    refetchInterval: 10000,
  });
  return (
    <div className="content-page">
      <div className="information">
        預約只保留本系統的模擬容量。開始時會再檢查外部空位、資料與餘額；可能因外部狀態改變而失敗。
      </div>
      <ErrorText error={query.error} />
      {!query.data?.results.length ? (
        <Empty text="還沒有預約。從地圖的車場詳情選擇一個時段。" />
      ) : (
        query.data.results.map((r) => (
          <article className="record-card" key={r.id}>
            <div>
              <span className={`status ${r.status === "ACTIVE" ? "live" : ""}`}>
                {stateName(r.status)}
              </span>
              <h3>{r.park_name}</h3>
              <p>
                {fmt(r.start_at)} → {fmt(r.end_at)}
              </p>
              <p className="small">
                車輛 #{r.vehicle_id} · 預約 #{r.id}
              </p>
              {r.failure_reason ? (
                <p className="inline-error">{r.failure_reason}</p>
              ) : null}
            </div>
            {r.status === "SCHEDULED" ? (
              <button
                className="secondary"
                disabled={busy || new Date(r.start_at) <= new Date()}
                onClick={() =>
                  void perform(`/reservations/${r.id}/cancel`).catch(() => {})
                }
              >
                取消預約
              </button>
            ) : null}
          </article>
        ))
      )}
    </div>
  );
}

function Claims() {
  const query = useQuery({
    queryKey: ["claims"],
    queryFn: () => get<List<Claim>>("/my/claims"),
    refetchInterval: 15000,
  });
  return (
    <div className="content-page">
      <div className="information">
        最多同時經營 5
        個車場。收益歸停車開始時的經營者；車場確認不可用時，系統會清退並保留歷史，圈定成本不退還。
      </div>
      <ErrorText error={query.error} />
      {!query.data?.results.length ? (
        <Empty text="目前沒有有效經營權。可到地圖圈定一個無主車場。" />
      ) : (
        query.data.results.map((c) => (
          <article className="record-card" key={c.id}>
            <div>
              <span className="district-label">{c.park.district}</span>
              <h3>{c.park.name}</h3>
              <p>{c.park.address}</p>
            </div>
            <div className="claim-metrics">
              <div>
                <b>{c.active_sessions}</b>
                <small>活動停車</small>
              </div>
              <div>
                <b>{c.income}</b>
                <small>累計收入 · 金币</small>
              </div>
            </div>
          </article>
        ))
      )}
    </div>
  );
}

function WalletPage({ perform, busy }: { perform: Perform; busy: boolean }) {
  const query = useQuery({
    queryKey: ["wallet"],
    queryFn: () => get<Wallet>("/my/wallet"),
  });
  const [confirm, setConfirm] = useState(false);
  const labels: Record<string, string> = {
    SIGNUP_GRANT: "初始金币",
    VEHICLE_PURCHASE: "購買車輛",
    VEHICLE_RECYCLE: "車輛回收",
    PARKING_CLAIM: "圈定經營權",
    PARKING_FEE: "停車支出",
    PARKING_INCOME: "經營收入",
  };
  return (
    <div className="content-page">
      <ErrorText error={query.error} />
      <div className="wallet-hero">
        <p className="eyebrow">YOUR COIN WALLET</p>
        <h2>
          {query.data?.player.balance || "—"} <small>金币</small>
        </h2>
        <p>所有收入與支出都有記錄；金币不能兌換現金。</p>
      </div>
      {query.data && query.data.player.balance_minor <= 0 ? (
        <div className="warning">
          餘額須恢復為正數才能開始新停車或預約；已有停車仍可結算。
        </div>
      ) : null}
      <h2>交易流水</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>交易</th>
              <th>時間</th>
              <th>變動</th>
              <th>交易後餘額</th>
              <th>關聯記錄</th>
            </tr>
          </thead>
          <tbody>
            {query.data?.transactions.map((t) => (
              <tr key={t.id}>
                <td>{labels[t.type] || t.type}</td>
                <td>{fmt(t.created_at)}</td>
                <td className={t.amount_minor > 0 ? "positive" : ""}>
                  {t.amount_minor > 0 ? "+" : ""}
                  {t.amount}
                </td>
                <td>{t.balance_after}</td>
                <td>{t.reference}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <section className="end-game">
        <h3>結束這次遊戲</h3>
        <p>
          關閉頁面不會結束遊戲。主動結束會取消未開始預約、釋放經營權並撤銷會話，歷史記錄保留。請先結束自己的全部停車。
        </p>
        <label className="check">
          <input
            type="checkbox"
            checked={confirm}
            onChange={(e) => setConfirm(e.target.checked)}
          />
          我確認結束遊戲並釋放經營權
        </label>
        <button
          className="danger"
          disabled={!confirm || busy}
          onClick={() =>
            void perform("/end-game", { confirm: true }).catch(() => {})
          }
        >
          確認結束遊戲
        </button>
      </section>
    </div>
  );
}
