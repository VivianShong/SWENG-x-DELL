'use client'

import { useEffect, useState } from "react";

export default function Home() {
    const [products, setProducts] = useState<any[]>([]);
    const [categories, setCategories] = useState<string[]>([]);
    const [viewCategory, setViewCategory] = useState('all');
    const [viewCategoryCode, setViewCategoryCode] = useState('all');
    const [viewBrand, setViewBrand] = useState('all');
    const [sortOrder, setSortOrder] = useState('default');
    const [displayedProducts, setDisplayedProducts] = useState<any[]>([]);
    const [boostPrefs, setBoostPrefs] = useState<{ productCategory: string; brand: string } | null>(null);

    const categoryCodeOptions = ['all', ...Array.from(new Set(products.map((p) => p.category_code))).sort()];
    const brandOptions = ['all', ...Array.from(new Set(products.map((p) => p.brand))).sort()];

    const updateProducts = () => {
      let filtered: any[] = products.filter((p) => {
        const matchCategory = viewCategory === 'all' || p.product_category === viewCategory;
        const matchCategoryCode = viewCategoryCode === 'all' || p.category_code === viewCategoryCode;
        const matchBrand = viewBrand === 'all' || p.brand === viewBrand;
        return matchCategory && matchCategoryCode && matchBrand;
      });

      filtered = [...filtered].sort((a, b) => {
        // Boost: items matching the cluster's preferred category/brand surface first
        if (boostPrefs) {
          const aScore = (a.product_category === boostPrefs.productCategory ? 2 : 0)
                       + (a.brand === boostPrefs.brand ? 1 : 0);
          const bScore = (b.product_category === boostPrefs.productCategory ? 2 : 0)
                       + (b.brand === boostPrefs.brand ? 1 : 0);
          if (bScore !== aScore) return bScore - aScore;
        }
        // Secondary: explicit price sort
        if (sortOrder === 'price-asc') return a.price - b.price;
        if (sortOrder === 'price-desc') return b.price - a.price;
        return 0;
      });

      setDisplayedProducts(filtered);
    };

      useEffect(() => {
        (async function () {
          const res = await fetch("/data/items.json");
          const data = await res.json();
          setProducts(data);
        })();

        (async function () {
          const res = await fetch("/data/metadata.json");
          const data = await res.json();
          setCategories(['all'].concat(data["categories"]));
        })();

        (async function () {
          try {
            const userSession = localStorage.getItem("user_session");
            if (!userSession) return;
            const res = await fetch(`http://localhost:8010/preferences/${userSession}`);
            if (!res.ok) return;
            const { filters } = await res.json();
            if (!filters) return;
            setBoostPrefs({ productCategory: filters.productCategory ?? "all", brand: filters.brand ?? "all" });
            if (filters.productCategory && filters.productCategory !== "all") setViewCategory(filters.productCategory);
            if (filters.categoryCode && filters.categoryCode !== "all") setViewCategoryCode(filters.categoryCode);
            if (filters.sortOrder && filters.sortOrder !== "default") setSortOrder(filters.sortOrder);
          } catch (_) {
            // Preferences are best-effort; silently fall back to defaults
          }
        })();

      }, []);

      useEffect(() => {
        updateProducts();
      }, [products, viewCategory, viewCategoryCode, viewBrand, sortOrder, boostPrefs]);
  return (
    <>
      <div className="overlay" data-overlay></div>

      {/* HEADER */}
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
                <ion-icon name="search-outline" suppressHydrationWarning></ion-icon>
              </button>
            </div>

            <div className="header-user-actions">
              <button className="action-btn">
                <ion-icon name="person-outline" suppressHydrationWarning></ion-icon>
              </button>

              <button className="action-btn">
                <ion-icon name="heart-outline" suppressHydrationWarning></ion-icon>
                <span className="count">0</span>
              </button>

              <button className="action-btn">
                <ion-icon name="bag-handle-outline" suppressHydrationWarning></ion-icon>
                <span className="count">0</span>
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* MAIN */}
      <main>
        <div className="product-container">
          <div className="container">
            <div className="product-box">
              <div className="product-main">
                <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center', marginBottom: '1rem' }}>
                  <label>
                    Category:{' '}
                    <select value={viewCategory} onChange={(e) => setViewCategory(e.target.value)}>
                      {categories.map((item, key) => (
                        <option key={key} value={item}>{item}</option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Type:{' '}
                    <select value={viewCategoryCode} onChange={(e) => setViewCategoryCode(e.target.value)}>
                      {categoryCodeOptions.map((item, key) => (
                        <option key={key} value={item}>{item}</option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Brand:{' '}
                    <select value={viewBrand} onChange={(e) => setViewBrand(e.target.value)}>
                      {brandOptions.map((item, key) => (
                        <option key={key} value={item}>{item}</option>
                      ))}
                    </select>
                  </label>

                  <label>
                    Sort by price:{' '}
                    <select value={sortOrder} onChange={(e) => setSortOrder(e.target.value)}>
                      <option value="default">Default</option>
                      <option value="price-asc">Low to High</option>
                      <option value="price-desc">High to Low</option>
                    </select>
                  </label>
                </div>

                <div className="product-grid">
                { displayedProducts.map((item, key) => (
                  <div className="showcase" key={key} id={`${item["id"]}`}>
                    <div className="showcase-banner" id={`${item["id"]}`}>
                      <img
                        src={item["imageSrc"]}
                        alt={item["name"]}
                        className="product-img default"
                        width={300}
                        id={`${item["id"]}`}
                      />
                      <img
                        src={item["imageSrc"]}
                        alt={item["name"]}
                        className="product-img hover"
                        width={300}
                        id={`${item["id"]}`}
                      />

                    </div>

                    <div className="showcase-content" id={`${item["id"]}`}>
                      <a href={"viewProduct?id="+item["id"]} className="showcase-category" id={`${item["id"]}`}>
                        Product
                      </a>

                      <h3>
                        <a href={"viewProduct?id="+item["id"]} className="showcase-title" id={`${item["id"]}`}>
                          {item["name"]}
                        </a>
                      </h3>

                      <div className="showcase-rating" id={`${item["id"]}`}>
                        <ion-icon name="star" suppressHydrationWarning id={`${item["id"]}`}></ion-icon>
                        <ion-icon name="star" suppressHydrationWarning id={`${item["id"]}`}></ion-icon>
                        <ion-icon name="star" suppressHydrationWarning id={`${item["id"]}`}></ion-icon>
                        <ion-icon name="star-outline" suppressHydrationWarning id={`${item["id"]}`}></ion-icon>
                        <ion-icon name="star-outline" suppressHydrationWarning id={`${item["id"]}`}></ion-icon>
                      </div>

                      <div className="price-box" id={`${item["id"]}`}>
                        <p className="price" id={`${item["id"]}`}>€{item["price"]}</p>
                      </div>
                    </div>
                  </div>))
                }
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </>
  );
}