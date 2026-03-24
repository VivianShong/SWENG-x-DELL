'use client'

import Image from "next/image";
import Icon from "@/components/Icon";
import { useEffect, useState, useMemo } from "react";

interface Product {
  id: number;
  name: string;
  description: string;
  price: number;
  product_category: string;
  category_code: string;
  brand: string;
  imageSrc: string;
}

export default function Home() {
    const [products, setProducts] = useState<Product[]>([]);
    const [categories, setCategories] = useState<string[]>([]);
    const [viewCategory, setViewCategory] = useState('all');
    const [viewCategoryCode, setViewCategoryCode] = useState('all');
    const [viewBrand, setViewBrand] = useState('all');
    const [sortOrder, setSortOrder] = useState('default');
    const [boostPrefs, setBoostPrefs] = useState<{ productCategory: string; brand: string; sortOrder: string } | null>(null);
    const [productPurchases, setProductPurchases] = useState<Record<number, number>>({});
    const [recommendedProducts, setRecommendedProducts] = useState<Product[]>([]);
    const [currentPage, setCurrentPage] = useState(1);
    const [recommendationOn, setRecommendationOn] = useState(true);
    const ITEMS_PER_PAGE = 6;

    const categoryCodeOptions = ['all', ...Array.from(new Set(products.map((p) => p.category_code))).sort()];
    const brandOptions = ['all', ...Array.from(new Set(products.map((p) => p.brand))).sort()];

    const displayedProducts = useMemo(() => {
      const filtered = products.filter((p) => {
        const matchCategory = viewCategory === 'all' || p.product_category === viewCategory;
        const matchCategoryCode = viewCategoryCode === 'all' || p.category_code === viewCategoryCode;
        const matchBrand = viewBrand === 'all' || p.brand === viewBrand;
        return matchCategory && matchCategoryCode && matchBrand;
      });

      return [...filtered].sort((a, b) => {
        if (recommendationOn) {
          // Boost: items matching the cluster's preferred category/brand surface first
          if (boostPrefs) {
            const aScore = (a.product_category === boostPrefs.productCategory ? 2 : 0)
                         + (a.brand === boostPrefs.brand ? 1 : 0);
            const bScore = (b.product_category === boostPrefs.productCategory ? 2 : 0)
                         + (b.brand === boostPrefs.brand ? 1 : 0);
            if (bScore !== aScore) return bScore - aScore;
          }
        }
        // Secondary: user-selected sort only (no cluster fallback when recommendation is off)
        const activeSortOrder = recommendationOn
          ? (sortOrder !== 'default' ? sortOrder : boostPrefs?.sortOrder ?? 'default')
          : sortOrder;
        if (activeSortOrder === 'price-asc') return a.price - b.price;
        if (activeSortOrder === 'price-desc') return b.price - a.price;
        if (activeSortOrder === 'popularity') return (productPurchases[b.id] ?? 0) - (productPurchases[a.id] ?? 0);
        return 0;
      });
    }, [products, viewCategory, viewCategoryCode, viewBrand, sortOrder, boostPrefs, productPurchases, recommendationOn]);

    useEffect(() => {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setCurrentPage(1);
    }, [viewCategory, viewCategoryCode, viewBrand]);

    const sendEnergyEvent = (eventType: string) => {
      const userId = localStorage.getItem('user_id');
      const userSession = localStorage.getItem('user_session');
      if (!userId || !userSession) return;
      const recOn = localStorage.getItem('recommendation_on');
      fetch('http://localhost:8010/events', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          event_type: eventType,
          user_id: parseInt(userId),
          user_session: userSession,
          event_time: new Date().toISOString(),
          recommendation: recOn === 'false' ? 'off' : 'on',
        }),
      }).catch(() => {});
    };

      useEffect(() => {
        const stored = localStorage.getItem('recommendation_on');
        // eslint-disable-next-line react-hooks/set-state-in-effect
        if (stored !== null) setRecommendationOn(stored === 'true');

        sendEnergyEvent('page_load');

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
            const res = await fetch("http://localhost:8010/product-stats");
            if (!res.ok) return;
            const { stats } = await res.json();
            const map: Record<number, number> = {};
            for (const s of stats) map[s.product_id] = s.purchases;
            setProductPurchases(map);
          } catch {
            // ignore
          }
        })();

        (async function () {
          try {
            const userSession = localStorage.getItem("user_session");
            if (!userSession) return;
            const res = await fetch(`http://localhost:8010/preferences/${userSession}`);
            if (!res.ok) return;
            const { filters } = await res.json();
            if (!filters) return;
            setBoostPrefs({
              productCategory: filters.productCategory ?? "all",
              brand: filters.brand ?? "all",
              sortOrder: filters.sortOrder ?? "default",
            });
          } catch {
            // Preferences are best-effort; silently fall back to defaults
          }
        })();

        (async function () {
          try {
            const userId = localStorage.getItem("user_id");
            if (!userId) return;
            const res = await fetch(`http://localhost:8010/recommendations/${userId}`);
            if (!res.ok) return;
            const { recommendations } = await res.json();
            if (!recommendations?.length) return;
            const itemsRes = await fetch("/data/items.json");
            const allItems = await itemsRes.json();
            const recProducts = recommendations
              .map((id: number) => allItems.find((p: Product) => p.id === id))
              .filter(Boolean);
            setRecommendedProducts(recProducts);
          } catch {
            // ignore
          }
        })();

      }, []);

      const visibleRecommendedProducts = recommendationOn ? recommendedProducts : [];

  return (
    <>
      <div className="overlay" data-overlay></div>

      {/* HEADER */}
      <header>
        <div className="header-main">
          <div className="container">
            <a href="#" className="header-logo">
              <Image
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
                <Icon name="search-outline" suppressHydrationWarning></Icon>
              </button>
            </div>

            <div className="header-user-actions">
              <button className="action-btn">
                <Icon name="person-outline" suppressHydrationWarning></Icon>
              </button>

              <button className="action-btn">
                <Icon name="heart-outline" suppressHydrationWarning></Icon>
                <span className="count">0</span>
              </button>

              <button className="action-btn">
                <Icon name="bag-handle-outline" suppressHydrationWarning></Icon>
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
                <div style={{
                  display: 'flex', gap: '0.75rem', flexWrap: 'wrap', alignItems: 'center',
                  marginBottom: '1.5rem', padding: '0.75rem 1rem',
                  background: 'var(--cultured)', borderRadius: 'var(--border-radius-md)',
                  border: '1px solid #e0e0e0'
                }}>
                  {([
                    { label: 'Category', value: viewCategory, setter: setViewCategory, options: categories },
                    { label: 'Type', value: viewCategoryCode, setter: setViewCategoryCode, options: categoryCodeOptions },
                    { label: 'Brand', value: viewBrand, setter: setViewBrand, options: brandOptions },
                  ] as const).map(({ label, value, setter, options }) => (
                    <label key={label} style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: 'var(--fs-8)', fontWeight: 'var(--weight-600)', color: 'var(--onyx)', textTransform: 'capitalize' }}>
                      {label}
                      <select value={value} onChange={(e) => setter(e.target.value)} style={{
                        fontSize: 'var(--fs-8)', padding: '4px 8px', borderRadius: 'var(--border-radius-sm)',
                        border: '1px solid #ccc', background: 'var(--white)', color: 'var(--eerie-black)',
                        cursor: 'pointer'
                      }}>
                        {options.map((item, key) => <option key={key} value={item}>{item}</option>)}
                      </select>
                    </label>
                  ))}
                  <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: 'var(--fs-8)', fontWeight: 'var(--weight-600)', color: 'var(--onyx)', marginLeft: 'auto' }}>
                    Sort
                    <select value={sortOrder} onChange={(e) => setSortOrder(e.target.value)} style={{
                      fontSize: 'var(--fs-8)', padding: '4px 8px', borderRadius: 'var(--border-radius-sm)',
                      border: '1px solid #ccc', background: 'var(--white)', color: 'var(--eerie-black)',
                      cursor: 'pointer'
                    }}>
                      <option value="default">Default</option>
                      <option value="price-asc">Price: Low to High</option>
                      <option value="price-desc">Price: High to Low</option>
                      <option value="popularity">Popularity</option>
                    </select>
                  </label>
                  <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: 'var(--fs-8)', fontWeight: 'var(--weight-700)', color: '#111111' }}>
                    <input
                      type="checkbox"
                      checked={recommendationOn}
                      onChange={() => setRecommendationOn((v) => {
                        localStorage.setItem('recommendation_on', String(!v));
                        return !v;
                      })}
                      style={{ cursor: 'pointer' }}
                    />
                    Recommendation Mode {recommendationOn ? 'ON' : 'OFF'}
                  </label>
                </div>

                {visibleRecommendedProducts.length > 0 && (
                <div style={{ marginBottom: '2rem' }}>
                  <h2 className="title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    Recommended for You
                    <span style={{ fontSize: 'var(--fs-9)', fontWeight: 'var(--weight-500)', background: '#0076CE', color: '#fff', padding: '2px 10px', borderRadius: '50px', letterSpacing: '0.5px' }}>
                      Based on your purchases
                    </span>
                  </h2>
                  <div className="product-grid">
                    {recommendedProducts.map((item, key) => (
                      <div className="showcase" key={key} id={`rec-${item["id"]}`} style={{ position: 'relative' }}>
                        <div className="showcase-banner" style={{position: 'relative', width: 300, height: 300}}>
                          <span className="showcase-badge" style={{ background: '#0076CE', color: '#fff', fontSize: 'var(--fs-11)', fontWeight: 'var(--weight-600)', padding: '3px 10px', borderRadius: 'var(--border-radius-sm)', position: 'absolute', top: 12, left: 12, zIndex: 3, textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                            Recommended
                          </span>
                          <Image src={item["imageSrc"]} alt={item["name"]} className="product-img default !object-contain" fill />
                          <Image src={item["imageSrc"]} alt={item["name"]} className="product-img hover !object-contain absolute top-0 left-0 transition-opacity duration-300 opacity-0 hover:opacity-100" fill />
                        </div>
                        <div className="showcase-content">
                          <a href={"viewProduct?id=" + item["id"]} className="showcase-category" style={{ textTransform: 'capitalize' }}>{item["product_category"]}</a>
                          <h3>
                            <a href={"viewProduct?id=" + item["id"]} className="showcase-title">{item["name"]}</a>
                          </h3>
                          <div className="price-box">
                            <p className="price">€{item["price"]}</p>
                          </div>
                          <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap', marginTop: '6px' }}>
                            {item["brand"] && (
                              <span style={{ fontSize: '0.7rem', padding: '2px 8px', borderRadius: '50px', background: '#f5f5f5', color: '#666', border: '1px solid #e0e0e0', fontWeight: 500, textTransform: 'capitalize' }}>
                                {item["brand"]}
                              </span>
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                  <h2 className="title" style={{ marginTop: '2rem' }}>All Products</h2>
                </div>
              )}

              <div className="product-grid">
                { displayedProducts.slice((currentPage - 1) * ITEMS_PER_PAGE, currentPage * ITEMS_PER_PAGE).map((item, key) => (
                  <div className="showcase" key={key} id={`${item["id"]}`}>
                    <div className="showcase-banner w-[300px] h-[300px] relative flex items-center justify-center p-4 bg-white overflow-hidden" id={`${item["id"]}`}>
                      <Image
                        src={item["imageSrc"]}
                        alt={item["name"]}
                        className="product-img default !object-contain"
                        fill
                        sizes="300px"
                        id={`${item["id"]}`}
                      />
                      <Image
                        src={item["imageSrc"]}
                        alt={item["name"]}
                        className="product-img hover !object-contain absolute top-0 left-0 transition-opacity duration-300 opacity-0 hover:opacity-100"
                        fill
                        sizes="300px"
                        id={`${item["id"]}`}
                      />

                    </div>

                    <div className="showcase-content" id={`${item["id"]}`}>
                      <a href={"viewProduct?id="+item["id"]} className="showcase-category" id={`${item["id"]}`} style={{ textTransform: 'capitalize' }}>
                        {item["product_category"]}
                      </a>

                      <h3>
                        <a href={"viewProduct?id="+item["id"]} className="showcase-title" id={`${item["id"]}`}>
                          {item["name"]}
                        </a>
                      </h3>

                      <div className="showcase-rating" id={`${item["id"]}`}>
                        <Icon name="star" suppressHydrationWarning id={`${item["id"]}`}></Icon>
                        <Icon name="star" suppressHydrationWarning id={`${item["id"]}`}></Icon>
                        <Icon name="star" suppressHydrationWarning id={`${item["id"]}`}></Icon>
                        <Icon name="star-outline" suppressHydrationWarning id={`${item["id"]}`}></Icon>
                        <Icon name="star-outline" suppressHydrationWarning id={`${item["id"]}`}></Icon>
                      </div>

                      <div className="price-box" id={`${item["id"]}`}>
                        <p className="price" id={`${item["id"]}`}>€{item["price"]}</p>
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
                  </div>))
                }
                </div>

              {/* Pagination */}
              {displayedProducts.length > ITEMS_PER_PAGE && (() => {
                const totalPages = Math.ceil(displayedProducts.length / ITEMS_PER_PAGE);
                return (
                  <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '0.4rem', padding: '2rem 0 1rem' }}>
                    <button
                      onClick={() => { setCurrentPage(p => Math.max(1, p - 1)); sendEnergyEvent('pagination'); }}
                      disabled={currentPage === 1}
                      style={{ padding: '6px 14px', borderRadius: 'var(--border-radius-sm)', border: '1px solid var(--cultured)', background: currentPage === 1 ? 'var(--cultured)' : 'var(--white)', color: currentPage === 1 ? 'var(--spanish-gray)' : 'var(--eerie-black)', cursor: currentPage === 1 ? 'default' : 'pointer', fontWeight: 'var(--weight-500)', fontSize: 'var(--fs-8)' }}
                    >
                      ‹ Prev
                    </button>

                    {Array.from({ length: totalPages }, (_, i) => i + 1).map(page => (
                      <button
                        key={page}
                        onClick={() => { setCurrentPage(page); sendEnergyEvent('pagination'); }}
                        style={{ padding: '6px 12px', borderRadius: 'var(--border-radius-sm)', border: '1px solid', borderColor: page === currentPage ? '#0076CE' : 'var(--cultured)', background: page === currentPage ? '#0076CE' : 'var(--white)', color: page === currentPage ? '#fff' : 'var(--eerie-black)', cursor: 'pointer', fontWeight: page === currentPage ? 'var(--weight-600)' : 'var(--weight-400)', fontSize: 'var(--fs-8)', minWidth: 36 }}
                      >
                        {page}
                      </button>
                    ))}

                    <button
                      onClick={() => { setCurrentPage(p => Math.min(totalPages, p + 1)); sendEnergyEvent('pagination'); }}
                      disabled={currentPage === totalPages}
                      style={{ padding: '6px 14px', borderRadius: 'var(--border-radius-sm)', border: '1px solid var(--cultured)', background: currentPage === totalPages ? 'var(--cultured)' : 'var(--white)', color: currentPage === totalPages ? 'var(--spanish-gray)' : 'var(--eerie-black)', cursor: currentPage === totalPages ? 'default' : 'pointer', fontWeight: 'var(--weight-500)', fontSize: 'var(--fs-8)' }}
                    >
                      Next ›
                    </button>
                  </div>
                );
              })()}

              </div>{/* closes product-main */}
            </div>
          </div>
        </div>
      </main>
    </>
  );
}