"use client"

import { useEffect, useMemo, useRef, useState } from "react";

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
  metric = "energy",
  lineColor,
  energyColor = "#0076CE",
  co2Color = "#22c55e",
  theme = "light",
}: {
  title: string;
  data: HistoryPoint[];
  metric?: "energy" | "co2";
  lineColor?: string;
  energyColor?: string;
  co2Color?: string;
  theme?: string;
}) {
  const MAX_VISIBLE_POINTS = 20;
  const width = 900;
  const height = 340;
  const padding = 60;
  const tooltipTopSpace = 40;

  type HoveredPoint = {
    x: number;
    y: number;
    time: string;
    value: number;
  };

  const svgRef = useRef<SVGSVGElement | null>(null);

  const parseTimeLabel = (value: string) => {
    const match = value.match(/(\d{1,2}):(\d{2})/);
    if (!match) return null;

    const hours = Number(match[1]);
    const minutes = Number(match[2]);

    if (Number.isNaN(hours) || Number.isNaN(minutes)) return null;
    return hours * 60 + minutes;
  };

  const formatMinutesAsTime = (totalMinutes: number) => {
    const normalisedMinutes = ((Math.round(totalMinutes) % 1440) + 1440) % 1440;
    const hours = Math.floor(normalisedMinutes / 60);
    const minutes = normalisedMinutes % 60;
    return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}`;
  };

  const isDark = theme === "dark";
  const resolvedLineColor = lineColor ?? (metric === "energy" ? energyColor : co2Color);
  const svgBg = isDark ? "#0f172a" : "#f8fafc";
  const gridColor = isDark ? "#334155" : "#e2e8f0";
  const axisColor = isDark ? "#475569" : "#b8c4d6";
  const labelColor = isDark ? "#94a3b8" : "#8a97a8";
  const titleColor = isDark ? "#94a3b8" : "#4a5568";

  const normalisedData =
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

  const isAggregated = normalisedData.length > MAX_VISIBLE_POINTS;

  const safeData =
    !isAggregated
      ? normalisedData
      : Array.from({ length: MAX_VISIBLE_POINTS }, (_, bucketIndex) => {
          const start = Math.floor((bucketIndex * normalisedData.length) / MAX_VISIBLE_POINTS);
          const end = Math.floor(((bucketIndex + 1) * normalisedData.length) / MAX_VISIBLE_POINTS);
          const bucket = normalisedData.slice(start, Math.max(start + 1, end));

          const bucketLength = bucket.length || 1;
          const firstPoint = bucket[0] ?? normalisedData[start];

          return {
            time: firstPoint.time,
            energy: bucket.reduce((sum, point) => sum + Number(point.energy || 0), 0) / bucketLength,
            co2: bucket.reduce((sum, point) => sum + Number(point.co2 || 0), 0) / bucketLength,
            total_events: bucket.reduce((sum, point) => sum + Number(point.total_events || 0), 0),
            recommendation_on_clicks: bucket.reduce((sum, point) => sum + Number(point.recommendation_on_clicks || 0), 0),
            recommendation_off_clicks: bucket.reduce((sum, point) => sum + Number(point.recommendation_off_clicks || 0), 0)
          };
        });

  const getMetricValue = (point: HistoryPoint) =>
    metric === "energy" ? Number(point.energy || 0) : Number(point.co2 || 0);

  const maxValue = Math.max(...safeData.map((d) => getMetricValue(d)), 1);

  const xFor = (index: number) => {
    if (safeData.length === 1) return padding;
    return padding + (index * (width - padding * 2)) / (safeData.length - 1);
  };

  const yFor = (value: number) => {
    return height - padding - (value / maxValue) * (height - padding * 2);
  };

  const metricPath = safeData
    .map((d, i) => `${i === 0 ? "M" : "L"} ${xFor(i)} ${yFor(getMetricValue(d))}`)
    .join(" ");

  const yTicks = 5;
  const tickValues = Array.from({ length: yTicks + 1 }, (_, i) => (maxValue / yTicks) * i);

  const xAxisLabels = useMemo(() => {
    if (!isAggregated || safeData.length <= 1) {
      return safeData.map((point) => point.time);
    }

    const startMinutes = parseTimeLabel(normalisedData[0]?.time ?? "");
    const endMinutes = parseTimeLabel(normalisedData[normalisedData.length - 1]?.time ?? "");

    if (startMinutes === null || endMinutes === null) {
      return safeData.map((point) => point.time);
    }

    const totalSpan = endMinutes - startMinutes;

    return safeData.map((_, index) => {
      if (index === 0) return formatMinutesAsTime(startMinutes);
      if (index === safeData.length - 1) return formatMinutesAsTime(endMinutes);

      const ratio = index / (safeData.length - 1);
      return formatMinutesAsTime(startMinutes + totalSpan * ratio);
    });
  }, [isAggregated, normalisedData, safeData]);

  const [hoveredPoint, setHoveredPoint] = useState<HoveredPoint | null>(null);
  const [showChartInfo, setShowChartInfo] = useState(false);

  const showTooltip = (index: number, point: HistoryPoint) => {
    const renderedSvgWidth = svgRef.current?.getBoundingClientRect().width ?? width;
    const renderedSvgHeight = svgRef.current?.getBoundingClientRect().height ?? height;
    const rawX = xFor(index);
    const rawY = yFor(getMetricValue(point));

    setHoveredPoint({
      x: (rawX / width) * renderedSvgWidth,
      y: (rawY / height) * renderedSvgHeight,
      time: xAxisLabels[index] ?? point.time,
      value: getMetricValue(point)
    });
  };

  const labelStep = Math.max(1, Math.ceil(safeData.length / 8));

  return (
    <div className="section-card" style={{ position: "relative" }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 18 }}>
        <div className="section-title" style={{ marginBottom: 0 }}>{title}</div>
        <div style={{ position: "relative" }}>
          <button
            type="button"
            onClick={() => setShowChartInfo((prev) => !prev)}
            aria-label="Chart information"
            title="Chart information"
            style={{
              width: 32,
              height: 32,
              borderRadius: "50%",
              border: "1px solid #d0d8e4",
              background: "#f8fafc",
              color: "#4a5568",
              fontSize: "0.95rem",
              fontWeight: 700,
              cursor: "pointer",
              display: "inline-flex",
              alignItems: "center",
              justifyContent: "center",
              lineHeight: 1
            }}
          >
            i
          </button>

          {showChartInfo && (
            <div
              style={{
                position: "absolute",
                top: 40,
                right: 0,
                width: 300,
                background: "#ffffff",
                border: "1px solid #d0d8e4",
                borderRadius: 12,
                boxShadow: "0 12px 28px rgba(0,0,0,0.12)",
                padding: "14px 16px",
                zIndex: 20
              }}
            >
              <div style={{ fontWeight: 700, fontSize: "0.9rem", color: "#0d1b2a", marginBottom: 8 }}>
                What these charts mean
              </div>
              <div style={{ fontSize: "0.84rem", color: "#4a5568", lineHeight: 1.6 }}>
                <div style={{ marginBottom: 8 }}>
                  <strong>Energy</strong> represents the estimated energy usage in joules generated by user interactions over time.
                </div>
                <div>
                  <strong>CO₂</strong> represents the estimated carbon emissions in grams associated with those interactions over time.
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
      <div className="section-divider"></div>

      <div style={{ fontSize: "0.9rem", fontWeight: 600, color: "#4a5568", marginBottom: "10px" }}>
        Trend of estimated Energy and CO₂ over time {isAggregated ? `(aggregated into ${MAX_VISIBLE_POINTS} buckets)` : ""}
      </div>

      <div style={{ display: "flex", gap: "18px", marginBottom: "12px", fontSize: "0.88rem", color: titleColor }}>
        <span>
          <span style={{ display: "inline-block", width: 12, height: 12, background: energyColor, borderRadius: 999, marginRight: 8 }}></span>
          Energy (J)
        </span>
        <span>
          <span style={{ display: "inline-block", width: 12, height: 12, background: co2Color, borderRadius: 999, marginRight: 8 }}></span>
          CO₂ (g)
        </span>
      </div>

      <div style={{ overflowX: "auto", overflowY: "visible" }}>
        <div style={{ position: "relative", width: "100%", minWidth: 700, paddingTop: tooltipTopSpace }}>
          <svg
            ref={svgRef}
            viewBox={`0 0 ${width} ${height}`}
            preserveAspectRatio="xMinYMin meet"
            style={{ width: "100%", height: "auto", background: "#f8fafc", borderRadius: 12, display: "block" }}
          >
          {tickValues.map((tick, i) => {
            const y = yFor(tick);
            return (
              <g key={`tick-${i}`}>
                <line x1={padding} y1={y} x2={width - padding} y2={y} stroke={gridColor} strokeDasharray="4 4" />
                <text x={padding - 10} y={y + 4} textAnchor="end" fontSize="11" fill={labelColor}>{tick.toFixed(2)}</text>
              </g>
            );
          })}

          <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} stroke={axisColor} strokeWidth="1.5" />
          <line x1={padding} y1={padding} x2={padding} y2={height - padding} stroke={axisColor} strokeWidth="1.5" />

          <path d={metricPath} fill="none" stroke={resolvedLineColor} strokeWidth="3" />

          {safeData.map((d, i) => (
            <g key={`point-${i}`}>
              {safeData.length <= 20 && (
                <>
                  <circle
                    cx={xFor(i)}
                    cy={yFor(getMetricValue(d))}
                    r="5"
                    fill={resolvedLineColor}
                  />
                  <circle
                    cx={xFor(i)}
                    cy={yFor(getMetricValue(d))}
                    r="12"
                    fill="transparent"
                    style={{ cursor: "pointer" }}
                    onMouseEnter={() => showTooltip(i, d)}
                    onMouseLeave={() => setHoveredPoint(null)}
                  />
                </>
              )}
              {i % labelStep === 0 && (
                <text x={xFor(i)} y={height - padding + 28} textAnchor="end" fontSize="11" fill="#8a97a8" transform={`rotate(-35 ${xFor(i)} ${height - padding + 28})`}>
                  {xAxisLabels[i]}
                </text>
              )}
            </g>
          ))}

          {safeData.map((d, i) => {
            const x = xFor(i);
            const leftBoundary = i === 0 ? padding : (xFor(i - 1) + x) / 2;
            const rightBoundary = i === safeData.length - 1 ? width - padding : (x + xFor(i + 1)) / 2;
            // const hoverWidth = Math.max(12, rightBoundary - leftBoundary);

            return (
              <rect
                key={`hover-zone-${i}`}
                x={Math.max(padding, leftBoundary)}
                y={padding}
                width={Math.max(12, Math.min(width - padding, rightBoundary) - Math.max(padding, leftBoundary))}
                height={height - padding * 2}
                fill="transparent"
                style={{ cursor: "pointer" }}
                onMouseEnter={() => showTooltip(i, d)}
                onMouseLeave={() => setHoveredPoint(null)}
              />
            );
          })}

          <text x={width / 2} y={height-6} textAnchor="middle" fontSize="13" fontWeight="600" fill="#4a5568">Time</text>
          <text x={18} y={height / 2} textAnchor="middle" fontSize="13" fontWeight="600" fill="#4a5568" transform={`rotate(-90 18 ${height / 2})`}>
            {metric === "energy" ? "Energy (J)" : "CO₂ (g)"}
          </text>
        </svg>

        {hoveredPoint && (
          <div
            style={{
              position: "absolute",
              left: hoveredPoint.x,
              top: hoveredPoint.y + tooltipTopSpace - 12,
              transform: "translate(-50%, -100%)",
              background: "#ffffff",
              border: "1px solid #d0d8e4",
              borderRadius: 10,
              padding: "10px 12px",
              boxShadow: "0 8px 24px rgba(0,0,0,0.12)",
              fontSize: "0.82rem",
              color: "#0d1b2a",
              pointerEvents: "none",
              whiteSpace: "nowrap",
              zIndex: 10
            }}
          >
            <div style={{ fontWeight: 600, marginBottom: 4 }}>{hoveredPoint.time}</div>
            <div>
              {metric === "energy"
                ? `Energy: ${hoveredPoint.value.toFixed(2)} J`
                : `CO₂: ${hoveredPoint.value.toFixed(3)} g`}
            </div>
          </div>
        )}
        </div>
      </div>
    </div>
  );
}

function TabbedMetricChart({
  title,
  data
}: {
  title: string;
  data: HistoryPoint[];
}) {
  const [activeMetric, setActiveMetric] = useState<"energy" | "co2">("energy");

const tabBaseStyle: React.CSSProperties = {
  borderTop: "1px solid #d0d8e4",
  borderLeft: "1px solid #d0d8e4",
  borderRight: "1px solid #d0d8e4",
  borderBottom: "none",
  borderTopLeftRadius: 14,
  borderTopRightRadius: 14,
  padding: "10px 18px",
  fontSize: "0.9rem",
  fontWeight: 600,
  cursor: "pointer",
  background: "#eef3f8",
  color: "#6b7a8d",
  marginRight: 8,
  transition: "all 0.2s ease",
  position: "relative",
  top: 1
};

const activeTabStyle: React.CSSProperties = {
  ...tabBaseStyle,
  background: "#ffffff",
  color: "#0d1b2a",
  borderTop: "1px solid #e8ecf0",
  borderLeft: "1px solid #e8ecf0",
  borderRight: "1px solid #e8ecf0",
  boxShadow: "0 -2px 8px rgba(0,0,0,0.03)"
};

  return (
    <div style={{ marginBottom: 20 }}>
      <div style={{ display: "flex", alignItems: "flex-end", paddingLeft: 16, marginBottom: -1 }}>
        <button
          type="button"
          onClick={() => setActiveMetric("energy")}
          style={activeMetric === "energy" ? activeTabStyle : tabBaseStyle}
        >
          Energy
        </button>
        <button
          type="button"
          onClick={() => setActiveMetric("co2")}
          style={activeMetric === "co2" ? activeTabStyle : tabBaseStyle}
        >
          CO₂
        </button>
      </div>

      <MiniLineChart
        title={title}
        data={data}
        metric={activeMetric}
        lineColor={activeMetric === "energy" ? "#0076CE" : "#22c55e"}
      />
    </div>
  );
}

interface UserStats {
  total_events: number;
  average_product_price: number;
  high_value_products_viewed: number;
  brand_distribution: Record<string, number>;
  energy_joules_total?: number;
  co2_grams_total?: number;
  recommendation_on_clicks?: number;
  recommendation_off_clicks?: number;
  sustainability_history?: HistoryPoint[];
}

interface UserSession {
  personas: string[];
  cluster_id?: number | null;
  statistics: UserStats;
}

interface User {
  user_id: string | number;
  sessions: UserSession[] | null;
}

export default function Dashboard() {
  const [users, setUsers] = useState<User[]>([]);
  const [totalUsers, setTotalUsers] = useState(0);
  const [viewedUser, setViewedUser] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [theme, setTheme] = useState("light");

  useEffect(() => {
    const savedTheme = localStorage.getItem("theme");
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (savedTheme) setTheme(savedTheme);
  }, []);

  useEffect(() => {
    localStorage.setItem("theme", theme);
  }, [theme]);

  useEffect(() => {
    const fetchSessions = async () => {
      try {
        const res = await fetch("http://localhost:8010/sessions");
        const data = await res.json();
        // eslint-disable-next-line @typescript-eslint/no-explicit-any
        const sorted = [...(data["users"] ?? [])].sort((a: any, b: any) => {
          if (a["user_id"] == null) return 1;
          if (b["user_id"] == null) return -1;
          return String(a["user_id"]).localeCompare(String(b["user_id"]));
        });
        setUsers(sorted);
        setTotalUsers(data["total_users"]);
      } catch (e) {
        console.error(e);
      }
    };

    fetchSessions();
    const interval = setInterval(fetchSessions, 5000);
    return () => clearInterval(interval);
  }, []);

  const effectiveViewedUser = viewedUser || (users.length > 0 ? String(users[0].user_id) : "");

  const currentUser = users.find((u) => String(u.user_id) === effectiveViewedUser);
  const currentSession = currentUser?.sessions && currentUser.sessions.length > 0 ? currentUser.sessions[0] : null;

  const personas = currentSession?.personas ?? [];
  const totalEvents = currentSession?.statistics?.total_events ?? 0;
  const averagePrice = currentSession?.statistics?.average_product_price ?? 0;
  const highValueProductsViewed = currentSession?.statistics?.high_value_products_viewed ?? 0;
  const brandDistribution = currentSession?.statistics?.brand_distribution ?? {};
  const clusterId = currentSession?.cluster_id ?? null;
  const energyTotal = currentSession?.statistics?.energy_joules_total ?? 0;
  const co2Total = currentSession?.statistics?.co2_grams_total ?? 0;
  const recommendationOnClicks = currentSession?.statistics?.recommendation_on_clicks ?? 0;
  const recommendationOffClicks = currentSession?.statistics?.recommendation_off_clicks ?? 0;
  const selectedHistory = currentSession?.statistics?.sustainability_history ?? [];

  const allUsersHistory = useMemo(() => {
    const byTime: Record<string, HistoryPoint> = {};
    users.forEach((user) => {
      (user.sessions || []).forEach((session: UserSession) => {
        const history = session?.statistics?.sustainability_history || [];
        history.forEach((point: HistoryPoint) => {
          if (!byTime[point.time]) {
            byTime[point.time] = { time: point.time, energy: 0, co2: 0, total_events: 0, recommendation_on_clicks: 0, recommendation_off_clicks: 0 };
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
    let events = 0, energy = 0, co2 = 0, recOn = 0, recOff = 0;
    users.forEach((user) => {
      (user.sessions || []).forEach((session: UserSession) => {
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
      <style>{`
        * { font-family: 'Inter', sans-serif; }
        body { background-color: ${theme === "dark" ? "#0f172a" : "#f5f7fa"}; color: ${theme === "dark" ? "#f1f5f9" : "#1a1a2e"}; }

        .navbar-custom {
          background: ${theme === "dark" ? "#1e293b" : "#ffffff"};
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
          color: ${theme === "dark" ? "#f1f5f9" : "#0d1b2a"};
          background: ${theme === "dark" ? "#0f172a" : "#f8fafc"};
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
        .stat-card-value { font-size: 1.8rem; font-weight: 700; color: ${theme === "dark" ? "#f1f5f9" : "#0d1b2a"}; }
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

        .stat-card,
        .section-card,
        .user-select-wrapper,
        .modal-box {
          background: ${theme === "dark" ? "#1e293b" : "#ffffff"};
          color: ${theme === "dark" ? "#f1f5f9" : "#0d1b2a"};
          border: 1px solid ${theme === "dark" ? "#334155" : "#e8ecf0"};
        }

        .page-title, .section-title {
          color: ${theme === "dark" ? "#f1f5f9" : "#0d1b2a"};
        }
      `}</style>

      {/* Navbar */}
      <nav className="navbar-custom">
        <div className="navbar-brand-text">
          <span className="dell-logo-dot">D</span>
          Dell User Context Engine
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          <button
            onClick={() => setTheme(theme === "light" ? "dark" : "light")}
            style={{
              background: "#0076CE",
              color: "#fff",
              borderRadius: 50,
              padding: "9px 20px",
              fontWeight: 600,
              fontSize: "0.88rem",
              border: "none",
              cursor: "pointer",
              fontFamily: "'Inter', sans-serif",
            }}
          >
            {theme === "light" ? "🌙 Dark" : "☀️ Light"}
          </button>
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
              fontFamily: "'Inter', sans-serif",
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

        {/* User Selector */}
        <div className="user-select-wrapper">
          <span className="user-select-label">👤 Select User</span>
          <select className="user-select-dropdown" onChange={handleChange} name="selection" id="selection" value={effectiveViewedUser}>
            {users.map((item, key) => (
              <option key={key} value={item.user_id}>{item.user_id}</option>
            ))}
          </select>
          <span style={{ color: '#a0aab4', fontSize: '0.85rem' }}>{totalUsers} users total</span>
        </div>

        {/* All Users Summary */}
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
                <div className="stat-card-value">{allUsersTotals.recOn} / {allUsersTotals.recOff}</div>
                <div className="stat-card-sub">Comparison across all users</div>
              </div>
            </div>
          </div>
        </div>

        <div className="section-card">
          <div className="section-title">📈 System Carbon & Energy Statistics</div>
            <div className="section-divider"></div>
            <iframe src={`http://localhost:3002/d-solo/energy-dashboard/user-session-energy?orgId=1&timezone=browser&refresh=10s&theme=${theme}&panelId=panel-1&__feature.dashboardScene=true`} width="100%" height="400" frameBorder="0"></iframe>
            <br></br>
            <div className="section-divider"></div>
            <iframe src={`http://localhost:3002/d-solo/energy-dashboard/user-session-energy?orgId=1&timezone=browser&refresh=10s&theme=${theme}&panelId=panel-2&__feature.dashboardScene=true`} width="100%" height="400" frameBorder="0"></iframe>
        </div>
        <MiniLineChart title="📈 All Users Energy & CO₂ Trend Over Time" data={allUsersHistory} theme={theme} />

        {/* Stat Cards */}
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
              <div className="stat-card-value">{averagePrice ? `€${Number(averagePrice).toFixed(2)}` : "—"}</div>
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
        </div>

        {/* Cluster ID + Energy cards */}
        <div className="row g-4 mb-4">
          <div className="col-md-3">
            <div className="stat-card">
              <div className="stat-card-icon">🔵</div>
              <div className="stat-card-label">Cluster ID</div>
              <div className="stat-card-value">{clusterId !== null ? clusterId : "—"}</div>
              <div className="stat-card-sub">K-means segment</div>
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

        <MiniLineChart title={`📈 User ${viewedUser} Energy & CO₂ Trend Over Time`} data={selectedHistory} theme={theme} />

        {/* Personas */}
        <div className="section-card">
          <div className="section-title">User - {effectiveViewedUser}&apos;s Personas</div>
          <div className="section-divider"></div>
          <div>
            {personas.length > 0
              ? personas.map((item, key) => (
                  <span key={key} className="badge-persona">{item}</span>
                ))
              : <span className="badge-persona">Loading...</span>
            }
          </div>
        </div>

        {/* Brand Loyalty */}
        <div className="section-card">
          <div className="section-title">🏷️ Brand Loyalty</div>
          <div className="section-divider"></div>
          {Object.entries(brandDistribution).length > 0
            ? Object.entries(brandDistribution).map(([key, value]) => (
                <div key={key} className="brand-row">
                  <span className="brand-name">{key}</span>
                  <span className="brand-value">{String(value)}</span>
                </div>
              ))
            : <p style={{ color: '#a0aab4', fontSize: '0.9rem' }}>Loading brand data...</p>
          }
        </div>

      </div>

      {/* Modal */}
      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal-box" onClick={(e) => e.stopPropagation()}>
            <div className="modal-title">⬡ About the Context Engine</div>
            <p className="modal-body-text">
              The Dell User Context Engine analyses real-time user behaviour to build dynamic personas and deliver personalised experiences.
            </p>
            <div className="modal-info-row">📊 Tracks green computing metrics & eco interactions</div>
            <div className="modal-info-row">⚡ Processes live events via Kafka event streams</div>
            <div className="modal-info-row">🤖 Builds dynamic user personas in real-time</div>
            <button className="modal-close-btn" onClick={() => setShowModal(false)}>Close</button>
          </div>
        </div>
      )}
    </>
  );
}
