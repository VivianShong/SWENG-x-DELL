'use client';

import { useState } from 'react';

export default function Dashboard() {
  const [showModal, setShowModal] = useState(false);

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

        body {
          background-color: #f5f7fa;
          color: #1a1a2e;
        }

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
          width: 28px;
          height: 28px;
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

        .page-title {
          font-weight: 700;
          font-size: 1.9rem;
          color: #0d1b2a;
          margin-bottom: 4px;
        }

        .page-subtitle {
          color: #8a97a8;
          font-size: 0.9rem;
          margin-bottom: 36px;
        }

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

        .stat-card-label {
          font-size: 0.72rem;
          text-transform: uppercase;
          letter-spacing: 1.4px;
          color: #0076CE;
          font-weight: 600;
          margin-bottom: 10px;
        }

        .stat-card-value {
          font-size: 1.8rem;
          font-weight: 700;
          color: #0d1b2a;
        }

        .stat-card-sub {
          font-size: 0.82rem;
          color: #a0aab4;
          margin-top: 4px;
        }

        .stat-card-icon {
          width: 42px;
          height: 42px;
          border-radius: 10px;
          background: #EBF5FF;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 1.2rem;
          margin-bottom: 16px;
        }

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
          padding: 8px 20px;
          border-radius: 50px;
          font-size: 0.88rem;
          font-weight: 600;
          border: 1px solid #c8e0f5;
          display: inline-block;
        }

        .event-pill {
          background: #f8fafc;
          border: 1px dashed #d0d8e4;
          border-radius: 10px;
          padding: 14px 20px;
          font-size: 0.85rem;
          color: #a0aab4;
          font-style: italic;
        }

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

        .btn-info-toggle:hover {
          background: #005fa3;
          box-shadow: 0 4px 16px rgba(0,118,206,0.4);
        }

        .dot-live {
          display: inline-block;
          width: 8px;
          height: 8px;
          border-radius: 50%;
          background: #22c55e;
          animation: pulse 1.5s infinite;
        }

        @keyframes pulse {
          0%, 100% { opacity: 1; box-shadow: 0 0 0 0 rgba(34,197,94,0.4); }
          50% { opacity: 0.7; box-shadow: 0 0 0 4px rgba(34,197,94,0); }
        }

        /* Modal */
        .modal-overlay {
          position: fixed;
          inset: 0;
          background: rgba(0,0,0,0.35);
          display: flex;
          align-items: center;
          justify-content: center;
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

        .modal-title {
          font-weight: 700;
          font-size: 1.3rem;
          color: #0d1b2a;
          margin-bottom: 14px;
        }

        .modal-body-text {
          color: #6b7a8d;
          font-size: 0.92rem;
          line-height: 1.75;
          margin-bottom: 28px;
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
          transition: background 0.2s;
          margin-right: 10px;
        }

        .modal-close-btn:hover { background: #e2e8f0; }

        .modal-info-row {
          background: #f8fafc;
          border-radius: 10px;
          padding: 14px 18px;
          margin-bottom: 10px;
          font-size: 0.85rem;
          color: #4a5568;
          border-left: 3px solid #0076CE;
        }
      `}</style>

      {/* Navbar */}
      <nav className="navbar-custom">
        <div className="navbar-brand-text">
          <span className="dell-logo-dot">D</span>
          Dell User Context Engine
        </div>
        <button className="btn-info-toggle" onClick={() => setShowModal(true)}>
          ℹ Engine Info
        </button>
      </nav>

      <div className="dashboard-wrapper">
        <h1 className="page-title">User Persona Dashboard</h1>
        <p className="page-subtitle">Real-time context engine · Powered by Dell Technologies</p>

        {/* Stat Cards */}
        <div className="row g-4 mb-4">
          <div className="col-md-4">
            <div className="stat-card">
              <div className="stat-card-icon">👤</div>
              <div className="stat-card-label">Current Persona</div>
              <div className="stat-card-value">—</div>
              <div className="stat-card-sub">Loading profile...</div>
            </div>
          </div>
          <div className="col-md-4">
            <div className="stat-card">
              <div className="stat-card-icon">⚡</div>
              <div className="stat-card-label">Energy Saved</div>
              <div className="stat-card-value">—</div>
              <div className="stat-card-sub">Green computing metric</div>
            </div>
          </div>
          <div className="col-md-4">
            <div className="stat-card">
              <div className="stat-card-icon">🌿</div>
              <div className="stat-card-label">Efficient Products Viewed</div>
              <div className="stat-card-value">—</div>
              <div className="stat-card-sub">Eco-conscious interactions</div>
            </div>
          </div>
        </div>

        {/* Persona Section */}
        <div className="section-card">
          <div className="section-title">👤 Current Persona</div>
          <div className="section-divider"></div>
          <span className="badge-persona">Loading...</span>
        </div>

        {/* Event Stream */}
        <div className="section-card">
          <div className="section-title">
            <span className="dot-live"></span> Event Stream
          </div>
          <div className="section-divider"></div>
          <div className="event-pill">Kafka events will appear here later.</div>
        </div>
      </div>

      {/* Popup Modal */}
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
            <br/>
            <button className="modal-close-btn" onClick={() => setShowModal(false)}>
              Close
            </button>
          </div>
        </div>
      )}
    </>
  );
}