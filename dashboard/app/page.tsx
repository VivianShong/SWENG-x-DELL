"use client"

import { useEffect, useState } from "react";

export default function Dashboard() {
  const [users, setUsers] = useState<any[]>([]);
  const [totalUsers, setTotalUsers] = useState(0);
  const [viewedUser, setViewedUser] = useState("");
  const [personas, setPersonas] = useState([]);
  const [totalEvents, setTotalEvents] = useState(0);
  const [highValueProductsViewed, setHighValueProductsViewed] = useState(0);
  const [averagePrice, setAveragePrice] = useState(0);
  const [brandDistribution, setBrandDistribution] = useState({});
  const [clusterId, setClusterId] = useState<number | null>(null);
  const [showModal, setShowModal] = useState(false);

  const fetchSessions = async () => {
    const res = await fetch("http://localhost:8010/sessions");
    const data = await res.json();
    const sorted = [...(data["users"] ?? [])].sort((a, b) => a["user_id"] - b["user_id"]);
    setUsers(sorted);
    setTotalUsers(data["total_users"]);
  };

  useEffect(() => {
    fetchSessions();
    const interval = setInterval(fetchSessions, 5000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (users.length > 0 && viewedUser === "") setViewedUser(users[0]["user_id"]);
  }, [users]);

  useEffect(() => {
    if (viewedUser != "") {
      var data: any = {};
      users.forEach((value) => {
        if (value["user_id"] == viewedUser) data = value;
      });
      if (!data["sessions"]) return;
      setPersonas(data["sessions"][0]["personas"]);
      setTotalEvents(data["sessions"][0]["statistics"]["total_events"]);
      setAveragePrice(data["sessions"][0]["statistics"]["average_product_price"]);
      setHighValueProductsViewed(data["sessions"][0]["statistics"]["high_value_products_viewed"]);
      setBrandDistribution(data["sessions"][0]["statistics"]["brand_distribution"]);
      setClusterId(data["sessions"][0]["cluster_id"] ?? null);
    }
  }, [viewedUser, users]);

  const handleChange = (event: React.ChangeEvent<HTMLSelectElement>) => {
    setViewedUser(event.target.value);
  };

  return (
    <>
      <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet" />
      <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet" />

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

      {/* Navbar */}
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
          <select className="user-select-dropdown" onChange={handleChange} name="selection" id="selection">
            {users.map((item, key) => (
              <option key={key} value={item["user_id"]}>{item["user_id"]}</option>
            ))}
          </select>
          <span style={{ color: '#a0aab4', fontSize: '0.85rem' }}>{totalUsers} users total</span>
        </div>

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

        {/* Cluster ID card */}
        <div className="row g-4 mb-4">
          <div className="col-md-3">
            <div className="stat-card">
              <div className="stat-card-icon">🔵</div>
              <div className="stat-card-label">Cluster ID</div>
              <div className="stat-card-value">{clusterId !== null ? clusterId : "—"}</div>
              <div className="stat-card-sub">K-means segment</div>
            </div>
          </div>
        </div>

        {/* Personas */}
        <div className="section-card">
          <div className="section-title">User - {viewedUser}'s Personas</div>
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

        {/* Event Stream */}
        <div className="section-card">
          <div className="section-title">
            <span className="dot-live"></span> Event Stream
          </div>
          <div className="section-divider"></div>
          <div style={{ background: '#f8fafc', border: '1px dashed #d0d8e4', borderRadius: '10px', padding: '14px 20px', fontSize: '0.85rem', color: '#a0aab4', fontStyle: 'italic' }}>
            Kafka events will appear here later.
          </div>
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