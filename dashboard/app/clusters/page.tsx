"use client"

import { useEffect, useState } from "react";
import Link from "next/link";

const API_BASE = "http://localhost:8010";

const CLUSTER_COLORS = [
  "#0076CE", // Dell blue
  "#ef4444", // red
  "#10b981", // green
  "#f59e0b", // amber
  "#8b5cf6", // violet
  "#06b6d4", // cyan
  "#f97316", // orange
  "#ec4899", // pink
];

interface RecommendationRule {
  rule_name: string;
  value: number;
  description: string;
}

interface ClusterPoint {
  user_session: string;
  cluster_id: number;
  pc1: number;
  pc2: number;
}

interface ClusterSummary {
  top_categories: [string, number][];
  product_categories: [string, number][];
  top_brands: [string, number][];
  top_price_tiers: [string, number][];
  avg_price: number;
}

interface ClusterFilters {
  productCategory: string;
  categoryCode: string;
  brand: string;
  sortOrder: string;
}

interface ClustersResponse {
  points: ClusterPoint[];
  total_users: number;
  n_clusters: number;
  cluster_sizes: Record<string, number>;
  cluster_summaries: Record<string, ClusterSummary>;
  cluster_names: Record<string, string>;
  cluster_filters: Record<string, ClusterFilters>;
}

interface Tooltip {
  svgX: number;
  svgY: number;
  point: ClusterPoint;
}

const SVG_W = 620;
const SVG_H = 400;
const PAD = 52;

function mapRange(v: number, dMin: number, dMax: number, rMin: number, rMax: number): number {
  return rMin + ((v - dMin) / (dMax - dMin || 1)) * (rMax - rMin);
}

export default function ClustersPage() {
  const [data, setData] = useState<ClustersResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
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
    fetch(`${API_BASE}/clusters`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json() as Promise<ClustersResponse>;
      })
      .then(setData)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const isDark = theme === "dark";

  return (
    <>
      <style>{`
        * { font-family: 'Inter', sans-serif; }
        body { background-color: ${isDark ? "#0f172a" : "#f5f7fa"}; color: ${isDark ? "#f1f5f9" : "#1a1a2e"}; }
        .navbar-custom {
          background: ${isDark ? "#1e293b" : "#ffffff"};
          padding: 14px 32px;
          box-shadow: 0 1px 12px rgba(0,0,0,0.08);
          display: flex; align-items: center; justify-content: space-between;
        }
        .navbar-brand-text {
          font-weight: 700; font-size: 1.2rem; color: #0076CE;
          display: flex; align-items: center; gap: 10px;
        }
        .dell-logo-dot {
          width: 28px; height: 28px; background: #0076CE; border-radius: 50%;
          display: inline-flex; align-items: center; justify-content: center;
          color: white; font-size: 0.75rem; font-weight: 800;
        }
        .back-link {
          color: #0076CE; font-size: 0.88rem; font-weight: 600;
          text-decoration: none; display: flex; align-items: center; gap: 6px;
        }
        .back-link:hover { opacity: 0.75; color: #0076CE; }
        .dashboard-wrapper { padding: 40px 48px; max-width: 1200px; margin: 0 auto; }
        .page-title { font-weight: 700; font-size: 1.9rem; color: ${isDark ? "#f1f5f9" : "#0d1b2a"}; margin-bottom: 4px; }
        .page-subtitle { color: #8a97a8; font-size: 0.9rem; margin-bottom: 36px; }
        .stat-card {
          background: ${isDark ? "#1e293b" : "#ffffff"};
          border: 1px solid ${isDark ? "#334155" : "#e8ecf0"};
          color: ${isDark ? "#f1f5f9" : "#0d1b2a"};
          border-radius: 14px;
          padding: 24px 28px; transition: box-shadow 0.2s, transform 0.2s; height: 100%;
        }
        .stat-card:hover { box-shadow: 0 6px 24px rgba(0,118,206,0.12); transform: translateY(-2px); }
        .stat-card-icon {
          width: 42px; height: 42px; border-radius: 10px; background: #EBF5FF;
          display: flex; align-items: center; justify-content: center;
          font-size: 1.2rem; margin-bottom: 16px;
        }
        .stat-card-label {
          font-size: 0.72rem; text-transform: uppercase; letter-spacing: 1.4px;
          color: #0076CE; font-weight: 600; margin-bottom: 8px;
        }
        .stat-card-value { font-size: 1.8rem; font-weight: 700; color: ${isDark ? "#f1f5f9" : "#0d1b2a"}; }
        .stat-card-sub { font-size: 0.82rem; color: #a0aab4; margin-top: 4px; }
        .section-card {
          background: ${isDark ? "#1e293b" : "#ffffff"};
          border: 1px solid ${isDark ? "#334155" : "#e8ecf0"};
          color: ${isDark ? "#f1f5f9" : "#0d1b2a"};
          border-radius: 14px;
          padding: 28px 32px; margin-bottom: 20px;
        }
        .section-title {
          font-weight: 600; font-size: 1rem; color: ${isDark ? "#f1f5f9" : "#0d1b2a"}; margin-bottom: 18px;
          display: flex; align-items: center; gap: 10px;
        }
        .section-divider {
          height: 2px; background: linear-gradient(90deg, #0076CE, transparent);
          margin-bottom: 24px; border-radius: 2px;
        }
        .legend-row {
          display: flex; align-items: center; gap: 10px; padding: 8px 0;
          border-bottom: 1px solid ${isDark ? "#334155" : "#f0f4f8"}; font-size: 0.88rem;
        }
        .legend-row:last-child { border-bottom: none; }
        .legend-bar-bg { flex: 1; height: 6px; background: ${isDark ? "#334155" : "#f0f4f8"}; border-radius: 3px; overflow: hidden; }
        .legend-bar-fill { height: 100%; border-radius: 3px; }
        .legend-pct { color: #8a97a8; font-size: 0.8rem; white-space: nowrap; min-width: 60px; text-align: right; }
        .empty-state { text-align: center; padding: 60px 20px; color: #a0aab4; }
        .empty-state-title { font-size: 1.1rem; font-weight: 600; color: ${isDark ? "#94a3b8" : "#4a5568"}; margin-bottom: 8px; }
        .empty-state-body { font-size: 0.88rem; line-height: 1.6; }
      `}</style>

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
          <Link className="back-link" href="/">← Back to Dashboard</Link>
        </div>
      </nav>

      <div className="dashboard-wrapper">
        <h1 className="page-title">Cluster Visualisation</h1>
        <p className="page-subtitle">
          PCA projection of normalised user features · K-means clusters · Updated daily
        </p>

        {loading && (
          <div className="section-card">
            <div className="empty-state">
              <div className="empty-state-title">Loading cluster data…</div>
            </div>
          </div>
        )}

        {error && (
          <div className="section-card">
            <div className="empty-state">
              <div className="empty-state-title">Failed to load clusters</div>
              <div className="empty-state-body">
                {error}<br />
                Is the ingest service running at <code>{API_BASE}</code>?
              </div>
            </div>
          </div>
        )}

        {!loading && !error && data && data.points.length === 0 && (
          <div className="section-card">
            <div className="empty-state">
              <div className="empty-state-title">No cluster data yet</div>
              <div className="empty-state-body">
                The clustering job runs 60 s after engine startup, then every 24 h.<br />
                At least 10 user sessions must exist in the database.
              </div>
            </div>
          </div>
        )}

        {!loading && !error && data && data.points.length > 0 && (
          <ClusterContent data={data} theme={theme} />
        )}
      </div>
    </>
  );
}

function SummaryRow({ label, items, color, theme }: { label: string; items: [string, number][]; color: string; theme: string }) {
  const isDark = theme === "dark";
  return (
    <div style={{ display: "flex", gap: 6, alignItems: "flex-start" }}>
      <span style={{ color: "#a0aab4", minWidth: 88, flexShrink: 0 }}>{label}:</span>
      {items.length === 0 ? (
        <span style={{ color: isDark ? "#475569" : "#d0d8e4" }}>—</span>
      ) : (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
          {items.map(([name, score]) => (
            <span
              key={name}
              style={{
                background: color + "18",
                border: `1px solid ${color}44`,
                color: isDark ? "#f1f5f9" : "#0d1b2a",
                borderRadius: 4,
                padding: "1px 6px",
                fontSize: "0.75rem",
                whiteSpace: "nowrap",
              }}
            >
              {name} <span style={{ color, fontWeight: 600 }}>{score.toFixed(2)}</span>
            </span>
          ))}
        </div>
      )}
    </div>
  );
}


function StatSection({ title, items, color, shortLabel = false, theme }: {
  title: string;
  items: [string, number][];
  color: string;
  shortLabel?: boolean;
  theme: string;
}) {
  const isDark = theme === "dark";
  const display = shortLabel
    ? items.map(([name, score]) => [name.split(".").pop() ?? name, score] as [string, number])
    : items;
  return (
    <div>
      <div style={{ fontSize: "0.72rem", fontWeight: 600, color: isDark ? "#94a3b8" : "#4a5568", marginBottom: 8, textTransform: "uppercase", letterSpacing: "0.8px" }}>
        {title}
      </div>
      {display.length === 0 ? (
        <span style={{ color: isDark ? "#475569" : "#d0d8e4", fontSize: "0.8rem" }}>—</span>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          {display.map(([name, score]) => (
            <div key={name} style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <span style={{ fontSize: "0.75rem", color: isDark ? "#f1f5f9" : "#0d1b2a", minWidth: 80, fontWeight: 500 }}>{name}</span>
              <div style={{ flex: 1, height: 5, background: isDark ? "#334155" : "#e8ecf0", borderRadius: 3, overflow: "hidden" }}>
                <div style={{ width: `${Math.round(score * 100)}%`, height: "100%", background: color, borderRadius: 3 }} />
              </div>
              <span style={{ color: "#8a97a8", fontSize: "0.75rem", minWidth: 36, textAlign: "right" }}>{Math.round(score * 100)}%</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

const DEFAULT_FILTERS: ClusterFilters = { productCategory: "all", categoryCode: "all", brand: "all", sortOrder: "default" };

const SORT_OPTIONS = [
  { value: "default", label: "Default" },
  { value: "price-asc", label: "Price: Low to High" },
  { value: "price-desc", label: "Price: High to Low" },
  { value: "popularity", label: "Popularity (Most Purchased)" },
];

function ClusterContent({ data, theme }: { data: ClustersResponse; theme: string }) {
  const [tooltip, setTooltip] = useState<Tooltip | null>(null);
  const [showPcaInfo, setShowPcaInfo] = useState(false);
  const { points, total_users, n_clusters, cluster_sizes, cluster_summaries } = data;
  const clusterIds = Array.from({ length: n_clusters }, (_, i) => i);

  const isDark = theme === "dark";
  const cardBg = isDark ? "#1e293b" : "#ffffff";
  const cardBorder = isDark ? "#334155" : "#e8ecf0";
  const panelBg = isDark ? "#0f172a" : "#f8fafc";
  const textPrimary = isDark ? "#f1f5f9" : "#0d1b2a";
  const textSecondary = isDark ? "#94a3b8" : "#4a5568";
  const textMuted = isDark ? "#64748b" : "#6b7a8d";
  const progressBg = isDark ? "#334155" : "#e8ecf0";
  const svgBg = isDark ? "#0f172a" : "#f8fafc";
  const svgGrid = isDark ? "#334155" : "#e8ecf0";
  const svgAxis = isDark ? "#475569" : "#d0d8e4";
  const svgLabel = isDark ? "#94a3b8" : "#a0aab4";

  // Cluster names — start from server data, updated on save
  const [clusterNames, setClusterNames] = useState<Record<string, string>>(data.cluster_names ?? {});

  // Modal state
  const [renameClusterId, setRenameClusterId] = useState<number | null>(null);
  const [clusterSummary, setSummary] = useState<ClusterSummary | null>(null);
  const [modalName, setModalName] = useState("");
  const [modalFilters, setModalFilters] = useState<ClusterFilters>(DEFAULT_FILTERS);
  const [modalSaving, setModalSaving] = useState(false);
  const [modalFeedback, setModalFeedback] = useState("");

  // Recommendation rules
  const [rules, setRules] = useState<RecommendationRule[]>([]);
  const [ruleEdits, setRuleEdits] = useState<Record<string, string>>({});
  const [ruleSaving, setRuleSaving] = useState<Record<string, boolean>>({});
  const [ruleFeedback, setRuleFeedback] = useState<Record<string, string>>({});

  useEffect(() => {
    fetch(`${API_BASE}/recommendation-rules`)
      .then((r) => r.json())
      .then((d) => {
        const fetched: RecommendationRule[] = d.rules ?? [];
        setRules(fetched);
        const edits: Record<string, string> = {};
        fetched.forEach((r) => { edits[r.rule_name] = String(r.value); });
        setRuleEdits(edits);
      })
      .catch(() => { });
  }, []);

  async function saveRule(ruleName: string) {
    const raw = ruleEdits[ruleName];
    const value = parseFloat(raw);
    if (isNaN(value)) return;
    setRuleSaving((s) => ({ ...s, [ruleName]: true }));
    try {
      const res = await fetch(`${API_BASE}/recommendation-rules/${ruleName}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ value }),
      });
      if (res.ok) {
        setRules((prev) => prev.map((r) => r.rule_name === ruleName ? { ...r, value } : r));
        setRuleFeedback((f) => ({ ...f, [ruleName]: "Saved" }));
        setTimeout(() => setRuleFeedback((f) => ({ ...f, [ruleName]: "" })), 2000);
      } else {
        setRuleFeedback((f) => ({ ...f, [ruleName]: "Error" }));
      }
    } catch {
      setRuleFeedback((f) => ({ ...f, [ruleName]: "Error" }));
    } finally {
      setRuleSaving((s) => ({ ...s, [ruleName]: false }));
    }
  }

  function toggleRename(id: number, summary: ClusterSummary) {
    const existing = data.cluster_filters?.[String(id)] ?? DEFAULT_FILTERS;
    setRenameClusterId(id);
    setSummary(summary);
    setModalName(data.cluster_names?.[String(id)] ?? "");
    setModalFilters({ ...DEFAULT_FILTERS, ...existing });
    setModalFeedback("");
  }

  async function saveClusterConfig() {
    if (renameClusterId === null) return;
    setModalSaving(true);
    try {
      const res = await fetch(`${API_BASE}/clusters/${renameClusterId}/config`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: modalName, filters: modalFilters }),
      });
      if (res.ok) {
        setClusterNames((prev) => ({ ...prev, [String(renameClusterId)]: modalName }));
        setModalFeedback("Saved");
        setTimeout(() => setModalFeedback(""), 2000);
      } else {
        setModalFeedback("Error saving");
      }
    } catch {
      setModalFeedback("Error saving");
    } finally {
      setModalSaving(false);
    }
  }

  const pc1s = points.map((p) => p.pc1);
  const pc2s = points.map((p) => p.pc2);
  const minPc1 = Math.min(...pc1s), maxPc1 = Math.max(...pc1s);
  const minPc2 = Math.min(...pc2s), maxPc2 = Math.max(...pc2s);
  const plotW = SVG_W - PAD * 2;
  const plotH = SVG_H - PAD * 2;

  const toXY = (p: ClusterPoint) => ({
    x: mapRange(p.pc1, minPc1, maxPc1, PAD, PAD + plotW),
    y: mapRange(p.pc2, minPc2, maxPc2, PAD + plotH, PAD), // flip: higher = up
  });

  const xTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => mapRange(t, 0, 1, minPc1, maxPc1));
  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((t) => mapRange(t, 0, 1, minPc2, maxPc2));

  return (
    <>
      {/* Stat cards */}
      <div className="row g-4 mb-4">
        {[
          { icon: "👥", label: "Total Users", value: total_users, sub: "Clustered sessions" },
          { icon: "🔵", label: "Clusters", value: n_clusters, sub: "K-means groups" },
          { icon: "📐", label: "Largest Cluster", value: Math.max(...Object.values(cluster_sizes)), sub: "Users in biggest group" },
          { icon: "⚡", label: "Avg. Cluster Size", value: Math.round(total_users / n_clusters), sub: "Users per cluster" },
        ].map(({ icon, label, value, sub }) => (
          <div key={label} className="col-md-3">
            <div className="stat-card">
              <div className="stat-card-icon">{icon}</div>
              <div className="stat-card-label">{label}</div>
              <div className="stat-card-value">{value}</div>
              <div className="stat-card-sub">{sub}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Scatter plot + legend */}
      <div className="section-card" style={{ position: "relative" }}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 18 }}>
          <div className="section-title" style={{ marginBottom: 0 }}>🗺️ PCA Scatter Plot</div>
          <div style={{ position: "relative" }}>
            <button
              type="button"
              onClick={() => setShowPcaInfo((prev) => !prev)}
              aria-label="PCA plot information"
              title="PCA plot information"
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

            {showPcaInfo && (
              <div
                style={{
                  position: "absolute",
                  top: 40,
                  right: 0,
                  width: 320,
                  background: "#ffffff",
                  border: "1px solid #d0d8e4",
                  borderRadius: 12,
                  boxShadow: "0 12px 28px rgba(0,0,0,0.12)",
                  padding: "14px 16px",
                  maxHeight: 260,
                  overflowY: "auto",
                  zIndex: 20
                }}
              >
                <div style={{ fontWeight: 700, fontSize: "0.9rem", color: "#0d1b2a", marginBottom: 8 }}>
                  What this plot shows
                </div>
                <div style={{ fontSize: "0.84rem", color: "#4a5568", lineHeight: 1.6, marginBottom: 12 }}>
                  <div style={{ marginBottom: 10 }}>
                    This PCA scatter plot shows how user sessions are grouped based on behavioural similarity after many behavioural features are reduced down to two principal components for visualisation.
                  </div>
                  <div style={{ marginBottom: 10 }}>
                    Each dot represents one user session, and the colour indicates which cluster that session belongs to.
                  </div>
                  <div>
                    Sessions that appear closer together are more similar in their overall behaviour, while sessions that are farther apart are more distinct.
                  </div>
                </div>

                <div style={{ fontWeight: 700, fontSize: "0.9rem", color: "#0d1b2a", marginBottom: 8 }}>
                  Why it is shown
                </div>
                <div style={{ fontSize: "0.84rem", color: "#4a5568", lineHeight: 1.6 }}>
                  <div style={{ marginBottom: 10 }}>
                    It is displayed here to give a quick visual overview of how well the clustering model is separating different types of user behaviour rather than only showing the cluster labels in a table.
                  </div>
                  <div style={{ marginBottom: 10 }}>
                    This is important because it helps you spot whether clusters are tightly grouped, overlapping, isolated, or unevenly distributed, which can indicate whether the segmentation is meaningful and reliable.
                  </div>
                  <div>
                    It is used to interpret cluster quality, compare behavioural groups, identify unusual or outlier sessions, and support decisions such as naming clusters, reviewing filters, and understanding how distinct each user segment really is.
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
        <div className="section-divider"></div>

        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          {/* SVG */}
          <div style={{ background: svgBg, border: `1px solid ${cardBorder}`, borderRadius: 12, padding: 8, flexShrink: 0 }}>
            <svg
              width="100%"
              height={SVG_H}
              viewBox={`0 0 ${SVG_W} ${SVG_H}`}
              preserveAspectRatio="xMidYMid meet"
              style={{ display: "block", overflow: "visible", width: "100%", height: "auto" }}
              onMouseLeave={() => setTooltip(null)}
            >
              {/* Grid */}
              {xTicks.map((v, i) => (
                <line key={i} x1={mapRange(v, minPc1, maxPc1, PAD, PAD + plotW)} y1={PAD} x2={mapRange(v, minPc1, maxPc1, PAD, PAD + plotW)} y2={PAD + plotH} stroke={svgGrid} strokeWidth={1} />
              ))}
              {yTicks.map((v, i) => (
                <line key={i} x1={PAD} y1={mapRange(v, minPc2, maxPc2, PAD + plotH, PAD)} x2={PAD + plotW} y2={mapRange(v, minPc2, maxPc2, PAD + plotH, PAD)} stroke={svgGrid} strokeWidth={1} />
              ))}

              {/* Axes */}
              <line x1={PAD} y1={PAD + plotH} x2={PAD + plotW} y2={PAD + plotH} stroke={svgAxis} strokeWidth={1.5} />
              <line x1={PAD} y1={PAD} x2={PAD} y2={PAD + plotH} stroke={svgAxis} strokeWidth={1.5} />

              {/* Tick labels */}
              {xTicks.map((v, i) => (
                <text key={i} x={mapRange(v, minPc1, maxPc1, PAD, PAD + plotW)} y={PAD + plotH + 18} textAnchor="middle" fill={svgLabel} fontSize={10}>
                  {v.toFixed(2)}
                </text>
              ))}
              {yTicks.map((v, i) => (
                <text key={i} x={PAD - 8} y={mapRange(v, minPc2, maxPc2, PAD + plotH, PAD) + 4} textAnchor="end" fill={svgLabel} fontSize={10}>
                  {v.toFixed(2)}
                </text>
              ))}

              {/* Axis labels */}
              <text x={PAD + plotW / 2} y={SVG_H - 6} textAnchor="middle" fill={textSecondary} fontSize={11} fontWeight={600}>PC 1</text>
              <text x={14} y={PAD + plotH / 2} textAnchor="middle" fill={textSecondary} fontSize={11} fontWeight={600} transform={`rotate(-90, 14, ${PAD + plotH / 2})`}>PC 2</text>

              {/* Points */}
              {clusterIds.map((cid) =>
                points
                  .filter((p) => p.cluster_id === cid)
                  .map((p) => {
                    const { x, y } = toXY(p);
                    return (
                      <circle
                        key={p.user_session}
                        cx={x} cy={y} r={6}
                        fill={CLUSTER_COLORS[cid % CLUSTER_COLORS.length]}
                        fillOpacity={0.75}
                        stroke={CLUSTER_COLORS[cid % CLUSTER_COLORS.length]}
                        strokeWidth={1.5}
                        style={{ cursor: "pointer" }}
                        onMouseEnter={() => setTooltip({ svgX: x, svgY: y, point: p })}
                        onMouseLeave={() => setTooltip(null)}
                      />
                    );
                  })
              )}

              {/* Tooltip */}
              {tooltip && (() => {
                const tx = Math.min(tooltip.svgX + 14, SVG_W - 178);
                const ty = Math.max(tooltip.svgY - 68, PAD);
                return (
                  <g>
                    <rect x={tx} y={ty} width={168} height={62} rx={8} fill="#0d1b2a" fillOpacity={0.92} />
                    <text x={tx + 10} y={ty + 18} fill="#ffffff" fontSize={11} fontWeight={700}>
                      Cluster {tooltip.point.cluster_id}
                    </text>
                    <text x={tx + 10} y={ty + 34} fill="#a0aab4" fontSize={10}>
                      {tooltip.point.user_session.length > 20
                        ? tooltip.point.user_session.slice(0, 20) + "…"
                        : tooltip.point.user_session}
                    </text>
                    <text x={tx + 10} y={ty + 50} fill="#6b7a8d" fontSize={10}>
                      PC1: {tooltip.point.pc1.toFixed(3)}  PC2: {tooltip.point.pc2.toFixed(3)}
                    </text>
                  </g>
                );
              })()}
            </svg>
          </div>

          {/* Legend + summaries */}
          <div style={{ width: "100%", maxWidth: 980, margin: "0 auto" }}>
            <div style={{ fontSize: "0.72rem", textTransform: "uppercase", letterSpacing: "1.4px", color: "#0076CE", fontWeight: 600, marginBottom: 14 }}>
              Cluster Breakdown
            </div>

            {clusterIds.map((id) => {
              const color = CLUSTER_COLORS[id % CLUSTER_COLORS.length];
              const size = cluster_sizes[String(id)] ?? 0;
              const pct = total_users > 0 ? Math.round((size / total_users) * 100) : 0;
              const summary = cluster_summaries[String(id)];
              return (
                <div key={id} style={{ marginBottom: 14, border: `1px solid ${cardBorder}`, borderRadius: 10, overflow: "hidden" }}>
                  {/* Cluster header row */}
                  <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "10px 14px", background: panelBg }}>
                    <span style={{ width: 12, height: 12, borderRadius: "50%", backgroundColor: color, flexShrink: 0, display: "inline-block" }} />
                    <span style={{ fontWeight: 600, color: textPrimary, flex: 1, cursor: "pointer" }} onClick={() => toggleRename(id, summary)}>
                      {clusterNames[String(id)] || `Cluster ${id}`}
                    </span>
                    <div style={{ width: 80, height: 5, background: progressBg, borderRadius: 3, overflow: "hidden" }}>
                      <div style={{ width: `${pct}%`, height: "100%", backgroundColor: color, borderRadius: 3 }} />
                    </div>
                    <span style={{ color: "#8a97a8", fontSize: "0.8rem", whiteSpace: "nowrap" }}>{size} ({pct}%)</span>
                  </div>
            <div style={{ overflowX: "auto", overflowY: "hidden", paddingBottom: 8, width: "100%" }}>
              <div style={{ display: "grid", gridAutoFlow: "column", gridAutoColumns: "360px", gap: 14, alignItems: "stretch", width: "max-content" }}>
                {clusterIds.map((id) => {
                  const color = CLUSTER_COLORS[id % CLUSTER_COLORS.length];
                  const size = cluster_sizes[String(id)] ?? 0;
                  const pct = total_users > 0 ? Math.round((size / total_users) * 100) : 0;
                  const summary = cluster_summaries[String(id)];
                  return (
                    <div key={id} style={{ border: "1px solid #e8ecf0", borderRadius: 10, overflow: "hidden", background: "#ffffff", minWidth: 0, minHeight: 240 }}>
                      {/* Cluster header row */}
                      <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "10px 14px", background: "#f8fafc" }}>
                        <span style={{ width: 12, height: 12, borderRadius: "50%", backgroundColor: color, flexShrink: 0, display: "inline-block" }} />
                        <span style={{ fontWeight: 600, color: "#0d1b2a", flex: 1, cursor: "pointer" }} onClick={() => toggleRename(id, summary)}>
                          {clusterNames[String(id)] || `Cluster ${id}`}
                        </span>
                        <div style={{ width: 80, height: 5, background: "#e8ecf0", borderRadius: 3, overflow: "hidden" }}>
                          <div style={{ width: `${pct}%`, height: "100%", backgroundColor: color, borderRadius: 3 }} />
                        </div>
                        <span style={{ color: "#8a97a8", fontSize: "0.8rem", whiteSpace: "nowrap" }}>{size} ({pct}%)</span>
                      </div>

                      {/* Summary rows */}
                      {summary && (
                        <div style={{ padding: "14px 16px", fontSize: "0.78rem", color: "#4a5568", display: "flex", flexDirection: "column", gap: 10 }}>
                          <SummaryRow label="Top categories" items={summary.top_categories} color={color} />
                          <SummaryRow label="Top brands" items={summary.top_brands} color={color} />
                          <SummaryRow label="Top price tiers" items={summary.top_price_tiers} color={color} />
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
            <div style={{ marginTop: 16, padding: "12px 14px", background: "#f8fafc", borderRadius: 10, borderLeft: "3px solid #0076CE", fontSize: "0.78rem", color: "#6b7a8d", lineHeight: 1.6 }}>
              Scores are normalised by monthly p99 baselines to exclude bot traffic.
            </div>
          </div>
        </div>
      </div>
      {renameClusterId !== null && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.35)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            zIndex: 1000,
          }}
          onClick={() => setRenameClusterId(null)}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              background: cardBg,
              borderRadius: 12,
              padding: 28,
              width: 860,
              boxShadow: "0 20px 60px rgba(0,0,0,0.2)",
              border: `1px solid ${cardBorder}`,
            }}
          >
            <h3 style={{ fontWeight: 700, marginBottom: 20, color: textPrimary }}>
              {clusterNames[String(renameClusterId)] || `Cluster ${renameClusterId}`}
              <span style={{ fontSize: "0.75rem", fontWeight: 400, color: "#8a97a8", marginLeft: 10 }}>
                id: {renameClusterId}
              </span>
            </h3>

            <div style={{ display: "flex", gap: 24 }}>
              {/* ── Left: cluster stats panel ── */}
              <div
                style={{
                  flex: "0 0 320px",
                  background: panelBg,
                  border: `1px solid ${cardBorder}`,
                  borderRadius: 10,
                  padding: 18,
                  display: "flex",
                  flexDirection: "column",
                  gap: 18,
                }}
              >
                <div style={{ fontSize: "0.72rem", textTransform: "uppercase", letterSpacing: "1.4px", color: "#0076CE", fontWeight: 600 }}>
                  Cluster Statistics
                </div>

                {clusterSummary && (
                  <>
                    <StatSection
                      title="Brand Distribution"
                      items={clusterSummary.top_brands}
                      color={CLUSTER_COLORS[renameClusterId % CLUSTER_COLORS.length]}
                      theme={theme}
                    />
                    <StatSection
                      title="Category Distribution"
                      items={clusterSummary.product_categories ?? []}
                      color={CLUSTER_COLORS[renameClusterId % CLUSTER_COLORS.length]}
                      theme={theme}
                    />
                    <StatSection
                      title="Category Code Distribution"
                      items={clusterSummary.top_categories}
                      color={CLUSTER_COLORS[renameClusterId % CLUSTER_COLORS.length]}
                      shortLabel
                      theme={theme}
                    />

                    {/* Price distribution */}
                    <div>
                      <div style={{ fontSize: "0.72rem", fontWeight: 600, color: textSecondary, marginBottom: 8, textTransform: "uppercase", letterSpacing: "0.8px" }}>
                        Price Distribution
                      </div>
                      {clusterSummary.top_price_tiers.length === 0 ? (
                        <span style={{ color: isDark ? "#475569" : "#d0d8e4", fontSize: "0.8rem" }}>—</span>
                      ) : (
                        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                          {clusterSummary.top_price_tiers.map(([tier, score]: [string, number]) => (
                            <div key={tier} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                              <span
                                style={{
                                  background: CLUSTER_COLORS[renameClusterId % CLUSTER_COLORS.length] + "18",
                                  border: `1px solid ${CLUSTER_COLORS[renameClusterId % CLUSTER_COLORS.length]}44`,
                                  borderRadius: 4,
                                  padding: "2px 8px",
                                  fontSize: "0.75rem",
                                  fontWeight: 600,
                                  color: textPrimary,
                                  minWidth: 72,
                                  textAlign: "center",
                                }}
                              >
                                {tier}
                              </span>
                              <div style={{ flex: 1, height: 5, background: progressBg, borderRadius: 3, overflow: "hidden" }}>
                                <div style={{ width: `${Math.round(score * 100)}%`, height: "100%", background: CLUSTER_COLORS[renameClusterId % CLUSTER_COLORS.length], borderRadius: 3 }} />
                              </div>
                              <span style={{ color: "#8a97a8", fontSize: "0.75rem", minWidth: 36, textAlign: "right" }}>{Math.round(score * 100)}%</span>
                            </div>
                          ))}
                          {clusterSummary.avg_price > 0 && (
                            <div style={{ marginTop: 4, fontSize: "0.78rem", color: textMuted }}>
                              Avg price: <strong>€{clusterSummary.avg_price.toFixed(2)}</strong>
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  </>
                )}
              </div>

              {/* ── Right: form fields ── */}
              <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 16 }}>
                {/* Cluster Name */}
                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  <label style={{ fontSize: 13, fontWeight: 600, color: textSecondary }}>Cluster name</label>
                  <input
                    value={modalName}
                    onChange={(e) => setModalName(e.target.value)}
                    placeholder={`Cluster ${renameClusterId}`}
                    style={{ padding: "8px 10px", borderRadius: 6, border: `1px solid ${cardBorder}`, fontSize: 13, outline: "none", background: panelBg, color: textPrimary }}
                    onFocus={(e) => (e.target.style.border = "1px solid #0076CE")}
                    onBlur={(e) => (e.target.style.border = `1px solid ${cardBorder}`)}
                  />
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  <label style={{ fontSize: 13, fontWeight: 600, color: textSecondary }}>Category</label>
                  <select
                    value={modalFilters.productCategory}
                    onChange={(e) => setModalFilters((f) => ({ ...f, productCategory: e.target.value }))}
                    style={{ padding: "8px 10px", borderRadius: 6, border: `1px solid ${cardBorder}`, fontSize: 13, background: panelBg, color: textPrimary }}
                  >
                    <option value="all">All</option>
                    {["consumer", "gaming", "business", "enterprise"].map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  <label style={{ fontSize: 13, fontWeight: 600, color: textSecondary }}>Type</label>
                  <select
                    value={modalFilters.categoryCode}
                    onChange={(e) => setModalFilters((f) => ({ ...f, categoryCode: e.target.value }))}
                    style={{ padding: "8px 10px", borderRadius: 6, border: `1px solid ${cardBorder}`, fontSize: 13, background: panelBg, color: textPrimary }}
                  >
                    <option value="all">All</option>
                    {clusterSummary?.top_categories.map(([name]: [string, number]) => (
                      <option key={name} value={name}>{name}</option>
                    ))}
                  </select>
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  <label style={{ fontSize: 13, fontWeight: 600, color: textSecondary }}>Brand</label>
                  <select
                    value={modalFilters.brand}
                    onChange={(e) => setModalFilters((f) => ({ ...f, brand: e.target.value }))}
                    style={{ padding: "8px 10px", borderRadius: 6, border: `1px solid ${cardBorder}`, fontSize: 13, background: panelBg, color: textPrimary }}
                  >
                    <option value="all">All</option>
                    {clusterSummary?.top_brands.map(([name]: [string, number]) => (
                      <option key={name} value={name}>{name}</option>
                    ))}
                  </select>
                </div>

                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  <label style={{ fontSize: 13, fontWeight: 600, color: textSecondary }}>Sort order</label>
                  <select
                    value={modalFilters.sortOrder}
                    onChange={(e) => setModalFilters((f) => ({ ...f, sortOrder: e.target.value }))}
                    style={{ padding: "8px 10px", borderRadius: 6, border: `1px solid ${cardBorder}`, fontSize: 13, background: panelBg, color: textPrimary }}
                  >
                    {SORT_OPTIONS.map(({ value, label }) => (
                      <option key={value} value={value}>{label}</option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            <div style={{ marginTop: 20, display: "flex", justifyContent: "flex-end", alignItems: "center", gap: 12 }}>
              {modalFeedback && (
                <span style={{ fontSize: "0.82rem", color: modalFeedback === "Saved" ? "#10b981" : "#ef4444" }}>
                  {modalFeedback}
                </span>
              )}
              <button style={{ background: isDark ? "#334155" : "#f0f4f8", border: "none", borderRadius: 6, padding: "6px 18px", color: textSecondary, fontWeight: 500, cursor: "pointer" }} onClick={() => setRenameClusterId(null)}>
                Cancel
              </button>
              <button
                style={{ background: "#0076CE", border: "none", color: "white", borderRadius: 6, padding: "6px 18px", fontWeight: 600, cursor: "pointer" }}
                onClick={saveClusterConfig}
                disabled={modalSaving}
              >
                {modalSaving ? "Saving…" : "Save"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* ── Recommendation Rules Editor ── */}
      <div className="section-card" style={{ marginTop: 20 }}>
        <div className="section-title">⚙️ Recommendation Rules</div>
        <div className="section-divider"></div>
        {rules.length === 0 ? (
          <div style={{ color: "#a0aab4", fontSize: "0.88rem" }}>No rules found — is the ingest service running?</div>
        ) : (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))", gap: 16 }}>
            {rules.map((rule) => (
              <div key={rule.rule_name} style={{ background: panelBg, border: `1px solid ${cardBorder}`, borderRadius: 10, padding: 16 }}>
                <div style={{ fontSize: "0.75rem", fontWeight: 700, color: "#0076CE", marginBottom: 4, fontFamily: "monospace" }}>
                  {rule.rule_name}
                </div>
                <div style={{ fontSize: "0.78rem", color: textMuted, marginBottom: 12, lineHeight: 1.5 }}>
                  {rule.description}
                </div>
                <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                  <input
                    type="number"
                    value={ruleEdits[rule.rule_name] ?? String(rule.value)}
                    onChange={(e) => setRuleEdits((prev) => ({ ...prev, [rule.rule_name]: e.target.value }))}
                    style={{
                      flex: 1, padding: "6px 10px", borderRadius: 6,
                      border: `1px solid ${cardBorder}`, fontSize: 13, outline: "none",
                      background: cardBg, color: textPrimary,
                    }}
                    onFocus={(e) => (e.target.style.border = "1px solid #0076CE")}
                    onBlur={(e) => (e.target.style.border = `1px solid ${cardBorder}`)}
                    step="any"
                  />
                  <button
                    style={{ background: "#0076CE", border: "none", borderRadius: 6, padding: "6px 14px", color: "white", fontSize: 13, fontWeight: 600, cursor: "pointer" }}
                    onClick={() => saveRule(rule.rule_name)}
                    disabled={ruleSaving[rule.rule_name]}
                  >
                    {ruleSaving[rule.rule_name] ? "…" : "Save"}
                  </button>
                  {ruleFeedback[rule.rule_name] && (
                    <span style={{ fontSize: "0.78rem", color: ruleFeedback[rule.rule_name] === "Saved" ? "#10b981" : "#ef4444", whiteSpace: "nowrap" }}>
                      {ruleFeedback[rule.rule_name]}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );
}
