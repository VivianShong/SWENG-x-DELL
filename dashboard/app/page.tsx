"use client"

import { useEffect, useMemo, useState } from "react";

type HistoryPoint = {
  time: string;
  energy: number;
  co2: number;
  total_events: number;
  recommendation_on_clicks: number;
  recommendation_off_clicks: number;
};

function MiniLineChart({
  title,
  data,
  energyColor = "#0076CE",
  co2Color = "#22c55e"
}: {
  title: string;
  data: HistoryPoint[];
  energyColor?: string;
  co2Color?: string;
}) {
  const width = 900;
  const height = 340;
  const padding = 60;

  const safeData =
    data.length > 0
      ? data
      : [
          {
            time: "00:00",
            energy: 0,
            co2: 0,
            total_events: 0,
            recommendation_on_clicks: 0,
            recommendation_off_clicks: 0
          }
        ];

  const maxValue = Math.max(
    ...safeData.map((d) => Math.max(Number(d.energy || 0), Number(d.co2 || 0))),
    1
  );

  const xFor = (index: number) => {
    if (safeData.length === 1) return padding;
    return padding + (index * (width - padding * 2)) / (safeData.length - 1);
  };

  const yFor = (value: number) => {
    return height - padding - (value / maxValue) * (height - padding * 2);
  };

  const energyPath = safeData
    .map((d, i) => `${i === 0 ? "M" : "L"} ${xFor(i)} ${yFor(Number(d.energy || 0))}`)
    .join(" ");

  const co2Path = safeData
    .map((d, i) => `${i === 0 ? "M" : "L"} ${xFor(i)} ${yFor(Number(d.co2 || 0))}`)
    .join(" ");

  const yTicks = 5;
  const tickValues = Array.from({ length: yTicks + 1 }, (_, i) => (maxValue / yTicks) * i);

  const labelStep =
    safeData.length > 18 ? 4 : safeData.length > 10 ? 2 : 1;

  return (
    <div className="section-card">
      <div className="section-title">{title}</div>
      <div className="section-divider"></div>

      <div
        style={{
          fontSize: "0.9rem",
          fontWeight: 600,
          color: "#4a5568",
          marginBottom: "10px"
        }}
      >
        Trend of estimated Energy and CO₂ over time
      </div>

      <div
        style={{
          display: "flex",
          gap: "18px",
          marginBottom: "12px",
          fontSize: "0.88rem",
          color: "#4a5568"
        }}
      >
        <span>
          <span
            style={{
              display: "inline-block",
              width: 12,
              height: 12,
              background: energyColor,
              borderRadius: 999,
              marginRight: 8
            }}
          ></span>
          Energy (J)
        </span>
        <span>
          <span
            style={{
              display: "inline-block",
              width: 12,
              height: 12,
              background: co2Color,
              borderRadius: 999,
              marginRight: 8
            }}
          ></span>
          CO₂ (g)
        </span>
      </div>

      <div style={{ overflowX: "auto" }}>
        <svg
          width={width}
          height={height}
          style={{
            width: "100%",
            minWidth: 700,
            background: "#f8fafc",
            borderRadius: 12
          }}
        >
          {tickValues.map((tick, i) => {
            const y = yFor(tick);
            return (
              <g key={`tick-${i}`}>
                <line
                  x1={padding}
                  y1={y}
                  x2={width - padding}
                  y2={y}
                  stroke="#e2e8f0"
                  strokeDasharray="4 4"
                />
                <text
                  x={padding - 10}
                  y={y + 4}
                  textAnchor="end"
                  fontSize="11"
                  fill="#8a97a8"
                >
                  {tick.toFixed(2)}
                </text>
              </g>
            );
          })}

          <line
            x1={padding}
            y1={height - padding}
            x2={width - padding}
            y2={height - padding}
            stroke="#b8c4d6"
            strokeWidth="1.5"
          />
          <line
            x1={padding}
            y1={padding}
            x2={padding}
            y2={height - padding}
            stroke="#b8c4d6"
            strokeWidth="1.5"
          />

          <path d={energyPath} fill="none" stroke={energyColor} strokeWidth="3" />
          <path d={co2Path} fill="none" stroke={co2Color} strokeWidth="3" />

          {safeData.map((d, i) => (
            <g key={`point-${i}`}>
              <circle cx={xFor(i)} cy={yFor(Number(d.energy || 0))} r="5" fill={energyColor} />
              <circle cx={xFor(i)} cy={yFor(Number(d.co2 || 0))} r="5" fill={co2Color} />

              {i % labelStep === 0 && (
                <text
                  x={xFor(i)}
                  y={height - padding + 28}
                  textAnchor="end"
                  fontSize="11"
                  fill="#8a97a8"
                  transform={`rotate(-35 ${xFor(i)} ${height - padding + 28})`}
                >
                  {d.time}
                </text>
              )}
            </g>
          ))}

          <text
            x={width / 2}
            y={height - 1}
            textAnchor="middle"
            fontSize="13"
            fontWeight="600"
            fill="#4a5568"
          >
            Time
          </text>

          <text
            x={18}
            y={height / 2}
            textAnchor="middle"
            fontSize="13"
            fontWeight="600"
            fill="#4a5568"
            transform={`rotate(-90 18 ${height / 2})`}
          >
            Energy / CO₂
          </text>
        </svg>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const [users, setUsers] = useState<any[]>([]);
  const [totalUsers, setTotalUsers] = useState(0);
  const [viewedUser, setViewedUser] = useState("");
  const [personas, setPersonas] = useState<string[]>([]);
  const [totalEvents, setTotalEvents] = useState(0);
  const [highValueProductsViewed, setHighValueProductsViewed] = useState(0);
  const [averagePrice, setAveragePrice] = useState(0);
  const [brandDistribution, setBrandDistribution] = useState<Record<string, number>>({});
  const [energyTotal, setEnergyTotal] = useState(0);
  const [co2Total, setCo2Total] = useState(0);
  const [recommendationOnClicks, setRecommendationOnClicks] = useState(0);
  const [recommendationOffClicks, setRecommendationOffClicks] = useState(0);
  const [selectedHistory, setSelectedHistory] = useState<HistoryPoint[]>([]);
  const [showModal, setShowModal] = useState(false);

  const fetchSessions = async () => {
    try {
      const res = await fetch("http://localhost:8010/sessions");
      const data = await res.json();

      const sorted = [...(data["users"] ?? [])].sort(
        (a, b) => Number(a["user_id"] ?? 0) - Number(b["user_id"] ?? 0)
      );

      setUsers(sorted);
      setTotalUsers(Number(data["total_users"] || 0));
    } catch (error) {
      console.error("Failed to fetch sessions:", error);
      setUsers([]);
      setTotalUsers(0);
    }
  };

  useEffect(() => {
    fetchSessions();
  }, []);

  useEffect(() => {
    if (users.length > 0) {
      setViewedUser(String(users[0]["user_id"]));
    } else {
      setViewedUser("");
    }
  }, [users]);

  useEffect(() => {
    if (viewedUser !== "") {
      let data: any = {};
      users.forEach((value) => {
        if (String(value["user_id"]) === String(viewedUser)) data = value;
      });

      const session = data?.sessions?.[0];
      const stats = session?.statistics || {};

      setPersonas(session?.personas || []);
      setTotalEvents(stats["total_events"] || 0);
      setAveragePrice(stats["average_product_price"] || 0);
      setHighValueProductsViewed(stats["high_value_products_viewed"] || 0);
      setBrandDistribution(stats["brand_distribution"] || {});
      setEnergyTotal(stats["energy_joules_total"] || 0);
      setCo2Total(stats["co2_grams_total"] || 0);
      setRecommendationOnClicks(stats["recommendation_on_clicks"] || 0);
      setRecommendationOffClicks(stats["recommendation_off_clicks"] || 0);
      setSelectedHistory(stats["sustainability_history"] || []);
    }
  }, [viewedUser, users]);

  const allUsersHistory = useMemo(() => {
    const byTime: Record<
      string,
      {
        time: string;
        energy: number;
        co2: number;
        total_events: number;
        recommendation_on_clicks: number;
        recommendation_off_clicks: number;
      }
    > = {};

    users.forEach((user) => {
      (user.sessions || []).forEach((session: any) => {
        const history = session?.statistics?.sustainability_history || [];
        history.forEach((point: HistoryPoint) => {
          if (!byTime[point.time]) {
            byTime[point.time] = {
              time: point.time,
              energy: 0,
              co2: 0,
              total_events: 0,
              recommendation_on_clicks: 0,
              recommendation_off_clicks: 0
            };
          }
          byTime[point.time].energy += Number(point.energy || 0);
          byTime[point.time].co2 += Number(point.co2 || 0);
          byTime[point.time].total_events += Number(point.total_events || 0);
          byTime[point.time].recommendation_on_clicks += Number(point.recommendation_on_clicks || 0);
          byTime[point.time].recommendation_off_clicks += Number(point.recommendation_off_clicks || 0);
        });
      });
    });

    return Object.values(byTime).sort((a, b) => a.time.localeCompare(b.time));
  }, [users]);

  const allUsersTotals = useMemo(() => {
    let events = 0;
    let energy = 0;
    let co2 = 0;
    let recOn = 0;
    let recOff = 0;

    users.forEach((user) => {
      (user.sessions || []).forEach((session: any) => {
        const stats = session?.statistics || {};
        events += Number(stats.total_events || 0);
        energy += Number(stats.energy_joules_total || 0);
        co2 += Number(stats.co2_grams_total || 0);
        recOn += Number(stats.recommendation_on_clicks || 0);
        recOff += Number(stats.recommendation_off_clicks || 0);
      });
    });

    return { events, energy, co2, recOn, recOff };
  }, [users]);

  const handleChange = (event: React.ChangeEvent<HTMLSelectElement>) => {
    setViewedUser(event.target.value);
  };

  return (
    <>
      <link
        href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
        rel="stylesheet"
      />
      <link
        href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap"
        rel="stylesheet"
      />

      <style>{`
        * { font-family: 'Inter', sans-serif; }
        body { background-color: #f5f7fa; color: #1a1a2e; }

        .navbar-custom {
          background: #ffffff;
          padding: 14px 32px;
          box-shadow: 0 1px 12px rgba(0,0,0,0.08);
          display: flex;
          align-items: center;
          justify-content: space-between;
        }
        .navbar-brand-text {
          font-weight: 700;
          font-size: 1.2rem;
          color: #0076CE;
          display: flex;
          align-items: center;
          gap: 10px;
        }
        .dell-logo-dot {
          width: 28px; height: 28px;
          background: #0076CE;
          border-radius: 50%;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          color: white;
          font-size: 0.75rem;
          font-weight: 800;
        }
        .dashboard-wrapper {
          padding: 40px 48px;
          max-width: 1200px;
          margin: 0 auto;
        }
        .page-title { font-weight: 700; font-size: 1.9rem; color: #0d1b2a; margin-bottom: 4px; }
        .page-subtitle { color: #8a97a8; font-size: 0.9rem; margin-bottom: 36px; }

        .user-select-wrapper {
          background: #ffffff;
          border: 1px solid #e8ecf0;
          border-radius: 14px;
          padding: 20px 28px;
          margin-bottom: 28px;
          display: flex;
          align-items: center;
          gap: 16px;
          flex-wrap: wrap;
        }
        .user-select-label {
          font-weight: 600;
          font-size: 0.85rem;
          color: #0076CE;
          text-transform: uppercase;
          letter-spacing: 1px;
          white-space: nowrap;
        }
        .user-select-dropdown {
          border: 1px solid #d0d8e4;
          border-radius: 8px;
          padding: 8px 14px;
          font-size: 0.9rem;
          color: #0d1b2a;
          background: #f8fafc;
          outline: none;
          cursor: pointer;
          min-width: 200px;
        }
        .user-select-dropdown:focus { border-color: #0076CE; }

        .stat-card {
          background: #ffffff;
          border: 1px solid #e8ecf0;
          border-radius: 14px;
          padding: 24px 28px;
          transition: box-shadow 0.2s ease, transform 0.2s ease;
          height: 100%;
        }
        .stat-card:hover {
          box-shadow: 0 6px 24px rgba(0,118,206,0.12);
          transform: translateY(-2px);
        }
        .stat-card-icon {
          width: 42px; height: 42px;
          border-radius: 10px;
          background: #EBF5FF;
          display: flex; align-items: center; justify-content: center;
          font-size: 1.2rem;
          margin-bottom: 16px;
        }
        .stat-card-label {
          font-size: 0.72rem;
          text-transform: uppercase;
          letter-spacing: 1.4px;
          color: #0076CE;
          font-weight: 600;
          margin-bottom: 8px;
        }
        .stat-card-value { font-size: 1.8rem; font-weight: 700; color: #0d1b2a; }
        .stat-card-sub { font-size: 0.82rem; color: #a0aab4; margin-top: 4px; }

        .section-card {
          background: #ffffff;
          border: 1px solid #e8ecf0;
          border-radius: 14px;
          padding: 28px 32px;
          margin-bottom: 20px;
        }
        .section-title {
          font-weight: 600;
          font-size: 1rem;
          color: #0d1b2a;
          margin-bottom: 18px;
          display: flex;
          align-items: center;
          gap: 10px;
        }
        .section-divider {
          height: 2px;
          background: linear-gradient(90deg, #0076CE, transparent);
          margin-bottom: 20px;
          border-radius: 2px;
        }
        .badge-persona {
          background: #EBF5FF;
          color: #0076CE;
          padding: 6px 16px;
          border-radius: 50px;
          font-size: 0.85rem;
          font-weight: 600;
          border: 1px solid #c8e0f5;
          display: inline-block;
          margin: 4px;
        }
        .brand-row {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 10px 0;
          border-bottom: 1px solid #f0f4f8;
          font-size: 0.9rem;
        }
        .brand-row:last-child { border-bottom: none; }
        .brand-name { color: #4a5568; font-weight: 500; }
        .brand-value { color: #0076CE; font-weight: 700; }

        .btn-info-toggle {
          background: #0076CE;
          border: none;
          border-radius: 50px;
          padding: 9px 24px;
          color: white;
          font-weight: 600;
          font-size: 0.88rem;
          cursor: pointer;
          transition: background 0.2s, box-shadow 0.2s;
          font-family: 'Inter', sans-serif;
          box-shadow: 0 2px 10px rgba(0,118,206,0.3);
        }
        .btn-info-toggle:hover { background: #005fa3; }

        .dot-live {
          display: inline-block;
          width: 8px; height: 8px;
          border-radius: 50%;
          background: #22c55e;
          animation: pulse 1.5s infinite;
        }
        @keyframes pulse {
          0%, 100% { opacity: 1; box-shadow: 0 0 0 0 rgba(34,197,94,0.4); }
          50% { opacity: 0.7; box-shadow: 0 0 0 4px rgba(34,197,94,0); }
        }

        .modal-overlay {
          position: fixed; inset: 0;
          background: rgba(0,0,0,0.35);
          display: flex; align-items: center; justify-content: center;
          z-index: 9999;
          backdrop-filter: blur(3px);
        }
        .modal-box {
          background: #ffffff;
          border-radius: 20px;
          padding: 40px;
          max-width: 460px;
          width: 90%;
          box-shadow: 0 24px 64px rgba(0,0,0,0.15);
          animation: popIn 0.22s ease;
        }
        @keyframes popIn {
          from { transform: scale(0.94); opacity: 0; }
          to   { transform: scale(1);   opacity: 1; }
        }
        .modal-title { font-weight: 700; font-size: 1.3rem; color: #0d1b2a; margin-bottom: 14px; }
        .modal-body-text { color: #6b7a8d; font-size: 0.92rem; line-height: 1.75; margin-bottom: 20px; }
        .modal-info-row {
          background: #f8fafc;
          border-radius: 10px;
          padding: 14px 18px;
          margin-bottom: 10px;
          font-size: 0.85rem;
          color: #4a5568;
          border-left: 3px solid #0076CE;
        }
        .modal-close-btn {
          background: #f0f4f8;
          border: none;
          border-radius: 50px;
          padding: 10px 28px;
          color: #4a5568;
          font-weight: 500;
          cursor: pointer;
          font-family: 'Inter', sans-serif;
          margin-top: 20px;
        }
        .modal-close-btn:hover { background: #e2e8f0; }
      `}</style>

      <nav className="navbar-custom">
        <div className="navbar-brand-text">
          <span className="dell-logo-dot">D</span>
          Dell User Context Engine
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <a
            href="/clusters"
            style={{
              background: "#f0f7ff",
              border: "1px solid #c8e0f5",
              borderRadius: 50,
              padding: "9px 20px",
              color: "#0076CE",
              fontWeight: 600,
              fontSize: "0.88rem",
              textDecoration: "none",
              fontFamily: "'Inter', sans-serif"
            }}
          >
            🗺️ View Clusters
          </a>
          <button className="btn-info-toggle" onClick={() => setShowModal(true)}>
            ℹ Engine Info
          </button>
        </div>
      </nav>

      <div className="dashboard-wrapper">
        <h1 className="page-title">User Persona Dashboard</h1>
        <p className="page-subtitle">Real-time context engine · Powered by Dell Technologies</p>

        <div className="user-select-wrapper">
          <span className="user-select-label">👤 Select User</span>
          <select
            className="user-select-dropdown"
            onChange={handleChange}
            name="selection"
            id="selection"
            value={viewedUser}
          >
            {users.map((item, key) => (
              <option key={key} value={String(item["user_id"])}>
                {item["user_id"]}
              </option>
            ))}
          </select>
          <span style={{ color: "#a0aab4", fontSize: "0.85rem" }}>{totalUsers} users total</span>
        </div>

        <div className="section-card">
          <div className="section-title">🌍 All Users Summary</div>
          <div className="section-divider"></div>
          <div className="row g-4">
            <div className="col-md-3">
              <div className="stat-card">
                <div className="stat-card-icon">📊</div>
                <div className="stat-card-label">All User Clicks</div>
                <div className="stat-card-value">{allUsersTotals.events}</div>
                <div className="stat-card-sub">Combined interactions</div>
              </div>
            </div>
            <div className="col-md-3">
              <div className="stat-card">
                <div className="stat-card-icon">⚡</div>
                <div className="stat-card-label">All User Energy</div>
                <div className="stat-card-value">{allUsersTotals.energy.toFixed(2)} J</div>
                <div className="stat-card-sub">Estimated total energy</div>
              </div>
            </div>
            <div className="col-md-3">
              <div className="stat-card">
                <div className="stat-card-icon">🌿</div>
                <div className="stat-card-label">All User CO₂</div>
                <div className="stat-card-value">{allUsersTotals.co2.toFixed(3)} g</div>
                <div className="stat-card-sub">Estimated emissions</div>
              </div>
            </div>
            <div className="col-md-3">
              <div className="stat-card">
                <div className="stat-card-icon">🔀</div>
                <div className="stat-card-label">Rec ON / OFF</div>
                <div className="stat-card-value">
                  {allUsersTotals.recOn} / {allUsersTotals.recOff}
                </div>
                <div className="stat-card-sub">Comparison across all users</div>
              </div>
            </div>
          </div>
        </div>

        <MiniLineChart title="📈 All Users Energy & CO₂ Trend Over Time" data={allUsersHistory} />

        <div className="row g-4 mb-4">
          <div className="col-md-3">
            <div className="stat-card">
              <div className="stat-card-icon">📊</div>
              <div className="stat-card-label">Total Events</div>
              <div className="stat-card-value">{totalEvents || "—"}</div>
              <div className="stat-card-sub">User interactions</div>
            </div>
          </div>
          <div className="col-md-3">
            <div className="stat-card">
              <div className="stat-card-icon">💎</div>
              <div className="stat-card-label">High Value Products</div>
              <div className="stat-card-value">{highValueProductsViewed || "—"}</div>
              <div className="stat-card-sub">Premium views</div>
            </div>
          </div>
          <div className="col-md-3">
            <div className="stat-card">
              <div className="stat-card-icon">💰</div>
              <div className="stat-card-label">Avg. Product Price</div>
              <div className="stat-card-value">
                {averagePrice ? `€${Number(averagePrice).toFixed(2)}` : "—"}
              </div>
              <div className="stat-card-sub">Per session</div>
            </div>
          </div>
          <div className="col-md-3">
            <div className="stat-card">
              <div className="stat-card-icon">👥</div>
              <div className="stat-card-label">Total Users</div>
              <div className="stat-card-value">{totalUsers || "—"}</div>
              <div className="stat-card-sub">Active profiles</div>
            </div>
          </div>

          <div className="col-md-3">
            <div className="stat-card">
              <div className="stat-card-icon">⚡</div>
              <div className="stat-card-label">Energy</div>
              <div className="stat-card-value">{energyTotal.toFixed(2)} J</div>
              <div className="stat-card-sub">Selected user estimate</div>
            </div>
          </div>
          <div className="col-md-3">
            <div className="stat-card">
              <div className="stat-card-icon">🌍</div>
              <div className="stat-card-label">CO₂</div>
              <div className="stat-card-value">{co2Total.toFixed(3)} g</div>
              <div className="stat-card-sub">Selected user emissions</div>
            </div>
          </div>
          <div className="col-md-3">
            <div className="stat-card">
              <div className="stat-card-icon">✅</div>
              <div className="stat-card-label">Rec ON Clicks</div>
              <div className="stat-card-value">{recommendationOnClicks}</div>
              <div className="stat-card-sub">Recommendation enabled</div>
            </div>
          </div>
          <div className="col-md-3">
            <div className="stat-card">
              <div className="stat-card-icon">⛔</div>
              <div className="stat-card-label">Rec OFF Clicks</div>
              <div className="stat-card-value">{recommendationOffClicks}</div>
              <div className="stat-card-sub">Recommendation disabled</div>
            </div>
          </div>
        </div>

        <MiniLineChart title={`📈 User ${viewedUser} Energy & CO₂ Trend Over Time`} data={selectedHistory} />

        <div className="section-card">
          <div className="section-title">User - {viewedUser}'s Personas</div>
          <div className="section-divider"></div>
          <div>
            {personas.length > 0 ? (
              personas.map((item, key) => (
                <span key={key} className="badge-persona">
                  {item}
                </span>
              ))
            ) : (
              <span className="badge-persona">Loading...</span>
            )}
          </div>
        </div>

        <div className="section-card">
          <div className="section-title">🏷️ Brand Loyalty</div>
          <div className="section-divider"></div>
          {Object.entries(brandDistribution).length > 0 ? (
            Object.entries(brandDistribution).map(([key, value]) => (
              <div key={key} className="brand-row">
                <span className="brand-name">{key}</span>
                <span className="brand-value">{String(value)}</span>
              </div>
            ))
          ) : (
            <p style={{ color: "#a0aab4", fontSize: "0.9rem" }}>Loading brand data...</p>
          )}
        </div>

        <div className="section-card">
          <div className="section-title">
            <span className="dot-live"></span> Event Stream
          </div>
          <div className="section-divider"></div>
          <div
            style={{
              background: "#f8fafc",
              border: "1px dashed #d0d8e4",
              borderRadius: "10px",
              padding: "14px 20px",
              fontSize: "0.85rem",
              color: "#a0aab4",
              fontStyle: "italic"
            }}
          >
            Click products on the mock website, then come back here to see energy and CO₂ updates.
          </div>
        </div>
      </div>

      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal-box" onClick={(e) => e.stopPropagation()}>
            <div className="modal-title">⬡ About the Context Engine</div>
            <p className="modal-body-text">
              The Dell User Context Engine analyses real-time user behaviour to build dynamic personas
              and deliver personalised experiences.
            </p>
            <div className="modal-info-row">📊 Tracks click-based energy and CO₂ metrics</div>
            <div className="modal-info-row">⚡ Processes live events via Kafka event streams</div>
            <div className="modal-info-row">🤖 Builds dynamic user personas in real-time</div>
            <button className="modal-close-btn" onClick={() => setShowModal(false)}>
              Close
            </button>
          </div>
        </div>
      )}
    </>
  );
}