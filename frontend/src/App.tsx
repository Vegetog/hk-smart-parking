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
  P: "Private car",
  M: "Motorcycle",
  L: "Light goods vehicle",
  H: "Heavy goods vehicle",
  C: "Coach / bus",
  T: "Container vehicle",
  B: "Light bus",
};
const NAV = [
  ["explore", "Explore map", "◎"],
  ["garage", "My garage", "▱"],
  ["parking", "Parking history", "P"],
  ["reservations", "Reservations", "▦"],
  ["claims", "My car parks", "⌂"],
  ["wallet", "Coin wallet", "◈"],
];
const fmt = (value: string | null) =>
  value
    ? new Date(value).toLocaleString("en-HK", {
        timeZone: "Asia/Hong_Kong",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
        second: "2-digit",
        hour12: false,
      })
    : "Not available";
const stateName = (value: string) =>
  (
    ({
      ACTIVE: "Active",
      COMPLETED: "Completed",
      SCHEDULED: "Scheduled",
      CANCELLED: "Cancelled",
      CANCELLED_BY_SYSTEM: "Cancelled by system",
      CANCELLED_BY_PLAYER_EXIT: "Player exited",
      FAILED_NO_CAPACITY: "Full at start",
      FAILED_DATA_STALE: "Stale data",
      FAILED_BALANCE: "Insufficient balance",
      FAILED_INCOMPATIBLE: "Conditions changed",
      FAILED_MISSED: "Time window missed",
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
      A classroom simulation, not an official parking or booking service. Coins and
      operating rights exist only in this system. Rates and height limits are
      extracted by AI and have not been confirmed by an operator. The 10-minute
      free period is a simulation rule; holiday charges may differ in reality.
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
      setMessage("Done. Your records are up to date.");
      await qc.invalidateQueries();
    },
    onError: (e: Error) => setMessage(e.message),
  });
  const perform: Perform = async (url, data = {}) => {
    if (!player && !["/players", "/sessions"].includes(url)) {
      setAuthOpen(true);
      throw new Error("Please sign in first.");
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
            <b>ParkLab</b>
            <small>HONG KONG PARKING LAB</small>
          </div>
        </a>
        <span className="course-pill">
          DSC5003 <i /> CLASSROOM DEMO
        </span>
        <div className="account">
          {player ? (
            <>
              <span className="wallet-mini">
                ◈{" "}
                <b>
                  {Number(player.balance).toLocaleString("en-HK", {
                    minimumFractionDigits: 2,
                  })}
                </b>
                <small>coins</small>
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
              Get started ↗
            </button>
          )}
        </div>
      </header>
      <div className="shell">
        <aside className="sidebar">
          <p className="eyebrow">YOUR CITY LAB</p>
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
            <span className="signal" /> REAL DATA · SIMULATED PARKING
            <p>Explore real car parks with simulated vehicles and coins. Every action has a clear history.</p>
            <a
              href="https://data.gov.hk/en-data/dataset/hk-td-tis_5-real-time-parking-vacancy-data"
              target="_blank"
              rel="noreferrer"
            >
              About the data ↗
            </a>
          </div>
        </aside>
        <main>
          <div className="page-heading">
            <div>
              <p className="eyebrow">HONG KONG / PARKING OBSERVATORY</p>
              <h1>{NAV.find((x) => x[0] === page)?.[1]}</h1>
              <p>
                {page === "explore"
                  ? "Find a space. Plan your next stop."
                  : "Every journey, clearly recorded."}
              </p>
            </div>
            <div className="live-tag">
              <span className="signal" /> Live sources · Local simulation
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
            <Empty text="Sign in with a nickname to see your vehicles, parking and coin history." />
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
              Data: HKSAR Transport Department / DATA.GOV.HK · Maps: Lands Department / CSDI Portal
            </span>
          </footer>
        </main>
      </div>
      {message ? (
        <div className="toast" role="status">
          <span>{message}</span>
          <button aria-label="Dismiss notification" onClick={() => setMessage("")}>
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
        <button className="close" aria-label="Browse the map first" onClick={close}>
          ×
        </button>
        <div className="modal-symbol">P↗</div>
        <p className="eyebrow">YOUR NEXT CITY ADVENTURE</p>
        <h2 id="auth-title">
          {register ? "Pick a nickname. Start exploring." : "Welcome back."}
        </h2>
        <p>
          Use a nickname, no password needed. This sign-in is for a controlled classroom demo. Please do not enter personal information.
        </p>
        <div className="segmented">
          <button
            className={register ? "active" : ""}
            onClick={() => setRegister(true)}
          >
            Create player
          </button>
          <button
            className={!register ? "active" : ""}
            onClick={() => setRegister(false)}
          >
            Sign in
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
            Your nickname
            <input
              autoFocus
              maxLength={40}
              value={nickname}
              onChange={(e) => setNickname(e.target.value)}
              placeholder="e.g. HarbourExplorer"
              required
            />
          </label>
          {register ? (
            <p className="grant-note">
              ◈ Start with 10,000 coins + 1 randomly assigned car park
            </p>
          ) : null}
          {error ? (
            <p className="inline-error" role="alert">
              {error}
            </p>
          ) : null}
          <button className="primary full" disabled={busy || !nickname.trim()}>
            {busy ? "Working…" : register ? "Create player →" : "Continue →"}
          </button>
        </form>
        <button className="text-button" onClick={close}>
          Browse the map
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
            aria-label="Search car parks"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search car parks…"
          />
        </label>
        <select
          aria-label="Vehicle type"
          value={type}
          onChange={(e) => setType(e.target.value)}
        >
          <option value="">All types</option>
          {Object.entries(TYPES).map(([k, v]) => (
            <option key={k} value={k}>
              {k} · {v}
            </option>
          ))}
        </select>
        <select
          aria-label="District"
          value={district}
          onChange={(e) => setDistrict(e.target.value)}
        >
          <option value="">All districts</option>
          {parks.data?.districts.map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <input
          className="compact"
          aria-label="Vehicle height in millimetres"
          type="number"
          min="0"
          value={height}
          onChange={(e) => setHeight(e.target.value)}
          placeholder="Height, mm"
        />
        <input
          className="compact"
          aria-label="Maximum hourly rate"
          type="number"
          min="0"
          value={price}
          onChange={(e) => setPrice(e.target.value)}
          placeholder="Max $/h"
        />
        <label className="check">
          <input
            type="checkbox"
            checked={onlyAvailable}
            onChange={(e) => setOnlyAvailable(e.target.checked)}
          />
          Ready to park
        </label>
      </div>
      <ErrorText error={parks.error} />
      <div className="explore-layout">
        <section className="park-results">
          <div className="list-heading">
            <span>
              <b>{parks.data?.total || 0}</b> car parks found
            </span>
            <small>Validated rates</small>
          </div>
          {parks.isPending ? (
            <Empty text="Loading car parks…" />
          ) : !rows.length ? (
            <Empty text="No matching car parks. Adjust your filters or try again later." />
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
                        ? "● Ready"
                        : !a?.occupancy.fresh
                          ? "Stale data"
                          : "Unavailable"}
                    </span>
                  </div>
                  <h3>{p.name}</h3>
                  <p>{p.address}</p>
                  <div className="park-card-bottom">
                    <div>
                      <b>{a?.occupancy.exact ? a.occupancy.effective : "—"}</b>
                      <span>Effective spaces</span>
                    </div>
                    <div>
                      <b>{a?.hourly_min ? `$${a.hourly_min}` : "—"}</b>
                      <span>from / hour</span>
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
                Previous
              </button>
              <span>
                {offset + 1} - {Math.min(offset + 100, parks.data?.total || 0)}
              </span>
              <button
                className="secondary"
                disabled={offset + 100 >= (parks.data?.total || 0)}
                onClick={() => setOffset(offset + 100)}
              >
                Next
              </button>
            </div>
          ) : null}
        </section>
        <div className="map-area">
          <Suspense fallback={<Empty text="Loading the map…" />}>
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
              <h2>Your next stop, on the map.</h2>
              <p>Select a map marker or a car park to see rates and availability.</p>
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
        <Empty text="Loading details…" />
      </div>
    );
  if (!park.data)
    return (
      <div className="detail">
        <button onClick={close}>Close</button>
        <ErrorText error={park.error} />
      </div>
    );
  const p = park.data;
  return (
    <section className="detail" aria-label="Car park details">
      <button className="close" aria-label="Close car park details" onClick={close}>
        ×
      </button>
      <p className="eyebrow">{p.district} / CAR PARK DETAILS</p>
      <h2>{p.name}</h2>
      <p className="address">{p.address}</p>
      <div className="owner">
        ⌂ {p.owner ? `Simulation operator: ${p.owner.nickname}` : "No simulation operator yet"}
        {!p.owner ? (
          <button
            disabled={busy}
            onClick={() =>
              void perform(`/parking-lots/${id}/claim`).catch(() => {})
            }
          >
            Claim · 1,000 coins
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
                      ? "Spaces available"
                      : "Full"
                    : "—"}
              </strong>
              <small>Source spaces</small>
            </div>
            <span>−</span>
            <div>
              <strong>
                {availability.occupancy.active + availability.occupancy.holds}
              </strong>
              <small>Local occupancy</small>
            </div>
            <span>=</span>
            <div>
              <strong>{availability.occupancy.effective ?? "—"}</strong>
              <small>Effective spaces</small>
            </div>
          </div>
          <p className="small">
            Source updated: {fmt(availability.operator_updated_at)}
            <br />
            Last received: {fmt(availability.received_at)}
          </p>
          {!availability.occupancy.fresh ? (
            <div className="warning">
              Source data is stale or missing. New parking and reservations are unavailable.
            </div>
          ) : null}
          <button
            className="text-button"
            disabled={busy}
            onClick={() =>
              void perform(`/parking-lots/${id}/refresh`).catch(() => {})
            }
          >
            ↻ Refresh spaces (30s cooldown)
          </button>
          <div className="fee-box">
            <span>Standard weekly hourly rate</span>
            <strong>
              ${availability.hourly_min || "—"}
              {availability.hourly_max !== availability.hourly_min
                ? ` – $${availability.hourly_max}`
                : ""}
            </strong>
            <p>
              Up to 10 minutes free. Longer stays are charged for the full duration, rounded up to whole hours.
              <br />
              Simulated holiday charges may differ from actual rates.
            </p>
          </div>
          <p className="small">
            Height limit:
            {availability.height_basis === "ASSUMED_UNLIMITED"
              ? "No simulated limit (source value: 0; not a real-world guarantee)"
              : availability.height_mm
                ? `${availability.height_mm / 1000} m`
                : "Unknown"}
          </p>
        </>
      ) : null}
      <label>
        Choose your vehicle
        <select
          value={vehicleId}
          onChange={(e) => setVehicleId(e.target.value)}
        >
          <option value="">Select a vehicle</option>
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
        <p className="small">Buy a vehicle in My garage first.</p>
      ) : null}
      <div className="segmented">
        <button
          className={!booking ? "active" : ""}
          onClick={() => setBooking(false)}
        >
          Park now
        </button>
        <button
          className={booking ? "active" : ""}
          onClick={() => setBooking(true)}
        >
          Reserve a time
        </button>
      </div>
      {booking ? (
        <>
          <label>
            Start (your local time)
            <input
              type="datetime-local"
              required
              value={start}
              onChange={(e) => setStart(e.target.value)}
            />
          </label>
          <label>
            End (your local time)
            <input
              type="datetime-local"
              required
              value={end}
              onChange={(e) => setEnd(e.target.value)}
            />
          </label>
          <p className="small">
            Start 1 minute to 24 hours from now; stay 5 minutes to 24 hours. Availability is checked again at the scheduled start.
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
        {!player ? "Sign in to start" : booking ? "Reserve in simulation →" : "Start simulated parking →"}
      </button>
      <p className="small">Simulation only · No real-world parking space is reserved.</p>
      <details>
        <summary>Original rates and source evidence</summary>
        {availability?.rate_rules?.map((r) => (
          <blockquote key={r.id}>{r.evidence_quote}</blockquote>
        ))}
        <p className="source-text">{p.remarks?.en || p.remarks?.tc}</p>
        <a href={p.source_url} target="_blank" rel="noreferrer">
          Transport Department source ↗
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
          My vehicles{" "}
          <small>
            {owned.data?.results.filter((v) => v.status === "ACTIVE").length ||
              0}
          </small>
        </h2>
        <ErrorText error={owned.error} />
        {!owned.data?.results.length ? (
          <Empty text="Your garage is empty. Choose your first vehicle below." />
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
                  {v.model.variant} · Height {v.model.height_mm} mm
                </p>
                <button
                  className="secondary"
                  disabled={busy || v.status !== "ACTIVE"}
                  onClick={() =>
                    void perform(`/vehicles/${v.id}/recycle`).catch(() => {})
                  }
                >
                  {v.status === "ACTIVE"
                    ? `Recycle · +${v.model.recycle_value} coins`
                    : "Recycled · History retained"}
                </button>
              </article>
            ))}
          </div>
        )}
      </section>
      <section>
        <h2>Choose your next vehicle</h2>
        <p className="section-caption">
          Each vehicle has a specific variant and a verified height source. Purchase and recycling prices are simulation settings.
        </p>
        <ErrorText error={models.error} />
        {models.isPending ? (
          <Empty text="Loading vehicles…" />
        ) : !models.data?.results.length ? (
          <Empty text="No vehicle models have passed source validation yet." />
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
                  <dt>Overall height</dt>
                  <dd>{m.height_mm} mm</dd>
                  <dt>Recycling value</dt>
                  <dd>{m.recycle_value} coins</dd>
                </dl>
                <a
                  className="small"
                  href={m.source_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  Manufacturer specifications ↗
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
                  Buy · {m.price} coins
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
        <Empty text="No parking history yet. Choose a car park on the map to begin." />
      ) : (
        query.data.results.map((s) => (
          <article className="record-card" key={s.id}>
            <div>
              <span className={`status ${s.status === "ACTIVE" ? "live" : ""}`}>
                {stateName(s.status)}
              </span>
              <h3>{s.park_name}</h3>
              <p>
                Vehicle #{s.vehicle_id} · Parking #{s.id}
              </p>
              <p className="small">
                Started {fmt(s.started_at)}
                {s.ended_at ? ` / Ended ${fmt(s.ended_at)}` : ""}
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
                End parking & pay
              </button>
            ) : (
              <strong className="fee-total">
                {s.charge?.total || "0.00"} <small>coins</small>
              </strong>
            )}
            {s.charge ? (
              <details className="charge-details">
                <summary>
                  {s.charge.free
                    ? "Free short stay"
                    : `${s.charge.billed_hours} billed ${s.charge.billed_hours === 1 ? "hour" : "hours"}`}{" "}
                  · View charge details
                </summary>
                <p>
                  Actual duration {s.charge.duration_seconds} seconds · Settled{" "}
                  {fmt(s.charge.settled_at)}
                </p>
                {s.charge.lines.map((line) => (
                  <div className="charge-line" key={line.hour_index}>
                    <span>
                      Hour {line.hour_index + 1} · {fmt(line.block_start_at)}
                    </span>
                    <b>{line.amount} coins</b>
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
        Reservations hold simulated capacity only. Availability, source freshness and your balance are checked again at the start, so a booking may fail if conditions change.
      </div>
      <ErrorText error={query.error} />
      {!query.data?.results.length ? (
        <Empty text="No reservations yet. Select a time in a car park’s details." />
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
                Vehicle #{r.vehicle_id} · Reservation #{r.id}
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
                Cancel reservation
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
        Operate up to 5 car parks. Income goes to the operator recorded when parking starts. If a car park becomes unavailable, operating rights are released and history is retained. Claim costs are not refunded.
      </div>
      <ErrorText error={query.error} />
      {!query.data?.results.length ? (
        <Empty text="You have no active operating rights. Claim an unowned car park on the map." />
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
                <small>Active parking</small>
              </div>
              <div>
                <b>{c.income}</b>
                <small>Total income · coins</small>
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
    SIGNUP_GRANT: "Welcome grant",
    VEHICLE_PURCHASE: "Vehicle purchase",
    VEHICLE_RECYCLE: "Vehicle recycling",
    PARKING_CLAIM: "Operating rights",
    PARKING_FEE: "Parking payment",
    PARKING_INCOME: "Parking income",
  };
  return (
    <div className="content-page">
      <ErrorText error={query.error} />
      <div className="wallet-hero">
        <p className="eyebrow">YOUR COIN WALLET</p>
        <h2>
          {query.data?.player.balance || "—"} <small>coins</small>
        </h2>
        <p>All income and spending are recorded. Coins have no cash value.</p>
      </div>
      {query.data && query.data.player.balance_minor <= 0 ? (
        <div className="warning">
          A positive balance is required for new parking or reservations. You can still settle existing parking.
        </div>
      ) : null}
      <h2>Transaction history</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Transaction</th>
              <th>Time</th>
              <th>Amount</th>
              <th>Balance after</th>
              <th>Reference</th>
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
        <h3>End this game</h3>
        <p>
          Closing this page does not end your game. Ending it cancels upcoming reservations, releases operating rights and signs you out. Your history is retained. End all active parking first.
        </p>
        <label className="check">
          <input
            type="checkbox"
            checked={confirm}
            onChange={(e) => setConfirm(e.target.checked)}
          />
          I confirm that I want to end this game and release my operating rights.
        </label>
        <button
          className="danger"
          disabled={!confirm || busy}
          onClick={() =>
            void perform("/end-game", { confirm: true }).catch(() => {})
          }
        >
          Confirm end game
        </button>
      </section>
    </div>
  );
}
