'use client'

import { useEffect, useMemo, useState } from "react";

type Product = {
  id: number;
  name: string;
  price: number;
  brand?: string;
  category_code?: string;
  description?: string;
  imageSrc?: string;
};

const INGEST_URL = "http://localhost:8010/events";

const getOrCreateSession = () => {
  if (typeof window === "undefined") return "demo-session";
  let session = localStorage.getItem("user_session");
  if (!session) {
    session = Math.random().toString(36).slice(2, 14);
    localStorage.setItem("user_session", session);
  }
  return session;
};

const getOrCreateUserId = () => {
  if (typeof window === "undefined") return 1001;
  let userId = localStorage.getItem("user_id");
  if (!userId) {
    userId = String(Math.floor(Math.random() * 900000) + 100000);
    localStorage.setItem("user_id", userId);
  }
  return Number(userId);
};

export default function Home() {
  const [products, setProducts] = useState<Product[]>([]);
  const [recommendationOn, setRecommendationOn] = useState(true);

  const userSession = useMemo(() => getOrCreateSession(), []);
  const userId = useMemo(() => getOrCreateUserId(), []);

  useEffect(() => {
    (async function () {
      const res = await fetch("/data/items.json");
      const data = await res.json();
      setProducts(data);
    })();
  }, []);

  const trackProductClick = async (item: Product) => {
    const payload = {
      event_type: "product_click",
      user_id: userId,
      user_session: userSession,
      event_time: new Date().toISOString(),
      product_id: item.id,
      brand: item.brand || "unknown",
      price: Number(item.price || 0),
      category_code: item.category_code || "unknown",
      product_details: {
        name: item.name,
        description: item.description || ""
      },
      interaction: {
        type: "click",
        target: "product_link"
      },
      recommendation: recommendationOn ? "on" : "off"
    };

    try {
      const response = await fetch(INGEST_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      });

      const result = await response.text();
      console.log("Tracking success:", response.status, result);
    } catch (error) {
      console.error("Failed to track product click:", error);
    }
  };

  const handleProductNavigation = async (
    e: React.MouseEvent<HTMLAnchorElement>,
    item: Product
  ) => {
    e.preventDefault();

    await trackProductClick(item);

    window.location.href = "viewProduct?id=" + item.id;
  };

  return (
    <>
      <div className="overlay" data-overlay></div>

      <header>
        <div className="header-main">
          <div className="container">
            <a href="#" className="header-logo">
              <img
                src="/assets/images/logo/logo.svg"
                alt="Anon's logo"
                width={120}
                height={36}
              />
            </a>

            <div className="header-search-container">
              <input
                type="search"
                name="search"
                className="search-field"
                placeholder="Enter your product name..."
              />

              <button className="search-btn">
                <ion-icon name="search-outline"></ion-icon>
              </button>
            </div>

            <div className="header-user-actions">
              <button className="action-btn">
                <ion-icon name="person-outline"></ion-icon>
              </button>

              <button className="action-btn">
                <ion-icon name="heart-outline"></ion-icon>
                <span className="count">0</span>
              </button>

              <button className="action-btn">
                <ion-icon name="bag-handle-outline"></ion-icon>
                <span className="count">0</span>
              </button>
            </div>
          </div>
        </div>
      </header>

      <main>
        <div className="container" style={{ padding: "20px 0" }}>
          <label style={{ display: "flex", gap: "10px", alignItems: "center", fontWeight: 600 }}>
            <input
              type="checkbox"
              checked={recommendationOn}
              onChange={() => setRecommendationOn((v) => !v)}
            />
            Recommendation mode {recommendationOn ? "ON" : "OFF"}
          </label>
        </div>

        <div className="product-container">
          <div className="container">
            <div className="product-box">
              <div className="product-main">
                <h2 className="title">New Products</h2>

                <div className="product-grid">
                  {products.map((item, key) => (
                    <div className="showcase" key={key}>
                      <div className="showcase-banner">
                        <img
                          src={item.imageSrc}
                          alt={item.name}
                          className="product-img default"
                          width={300}
                        />
                        <img
                          src={item.imageSrc}
                          alt={item.name}
                          className="product-img hover"
                          width={300}
                        />
                      </div>

                      <div className="showcase-content">
                        <a
                          href={"viewProduct?id=" + item.id}
                          className="showcase-category"
                          onClick={(e) => handleProductNavigation(e, item)}
                        >
                          Product
                        </a>

                        <h3>
                          <a
                            href={"viewProduct?id=" + item.id}
                            className="showcase-title"
                            onClick={(e) => handleProductNavigation(e, item)}
                          >
                            {item.name}
                          </a>
                        </h3>

                        <div className="showcase-rating">
                          <ion-icon name="star"></ion-icon>
                          <ion-icon name="star"></ion-icon>
                          <ion-icon name="star"></ion-icon>
                          <ion-icon name="star-outline"></ion-icon>
                          <ion-icon name="star-outline"></ion-icon>
                        </div>

                        <div className="price-box">
                          <p className="price">{item.price}</p>
                        </div>
                      </div>

                      <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginTop: '6px' }}>
                        {item["product_category"] && (
                          <span style={{
                            fontSize: '0.7rem', padding: '2px 8px', borderRadius: '50px',
                            background: '#f0f7ff', color: '#0076CE', border: '1px solid #c8e0f5',
                            fontWeight: 500, textTransform: 'capitalize'
                          }}>
                            {item["product_category"]}
                          </span>
                        )}
                        {item["brand"] && (
                          <span style={{
                            fontSize: '0.7rem', padding: '2px 8px', borderRadius: '50px',
                            background: '#f5f5f5', color: '#666', border: '1px solid #e0e0e0',
                            fontWeight: 500, textTransform: 'capitalize'
                          }}>
                            {item["brand"]}
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>

              </div>
            </div>
          </div>
        </div>
      </main>
    </>
  );
}