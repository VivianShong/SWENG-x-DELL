'use client'

import { useEffect, useState } from "react";
import Header from "@/components/Header";

// Deterministic rating 3.0–5.0 in 0.5 steps, seeded by product id
function getProductRating(id: number): number {
  const hash = Math.abs((id * 2654435761) & 0xffffffff);
  return 3.0 + (hash % 5) * 0.5; // 3.0 | 3.5 | 4.0 | 4.5 | 5.0
}

function StarRating({ id }: { id: number }) {
  const rating = getProductRating(id);
  const full = Math.floor(rating);
  const half = rating % 1 === 0.5;
  const empty = 5 - full - (half ? 1 : 0);
  return (
    <div className="showcase-rating">
      {Array.from({ length: full }).map((_, i) => (
        <ion-icon key={`f${i}`} name="star" suppressHydrationWarning style={{ color: '#f5a623' }}></ion-icon>
      ))}
      {half && <ion-icon name="star-half" suppressHydrationWarning style={{ color: '#f5a623' }}></ion-icon>}
      {Array.from({ length: empty }).map((_, i) => (
        <ion-icon key={`e${i}`} name="star-outline" suppressHydrationWarning style={{ color: '#f5a623' }}></ion-icon>
      ))}
      <span style={{ fontSize: 'var(--fs-10)', color: 'var(--sonic-silver)', marginLeft: 4 }}>{rating.toFixed(1)}</span>
    </div>
  );
}

export default function Home() {
    const [products, setProducts] = useState<any[]>([]);
    const [categories, setCategories] = useState<string[]>([]);
    const [viewCategory, setViewCategory] = useState('all');
    const [viewCategoryCode, setViewCategoryCode] = useState('all');
    const [viewBrand, setViewBrand] = useState('all');
    const [sortOrder, setSortOrder] = useState('default');
    const [displayedProducts, setDisplayedProducts] = useState<any[]>([]);
    const [boostPrefs, setBoostPrefs] = useState<{ productCategory: string; brand: string; sortOrder: string } | null>(null);
    const [productPurchases, setProductPurchases] = useState<Record<number, number>>({});
    const [recommendedProducts, setRecommendedProducts] = useState<any[]>([]);
    const [currentPage, setCurrentPage] = useState(1);
    const ITEMS_PER_PAGE = 6;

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
        // Secondary: user-selected sort, then cluster-recommended sort
        const activeSortOrder = sortOrder !== 'default' ? sortOrder : boostPrefs?.sortOrder ?? 'default';
        if (activeSortOrder === 'price-asc') return a.price - b.price;
        if (activeSortOrder === 'price-desc') return b.price - a.price;
        if (activeSortOrder === 'popularity') return (productPurchases[b.id] ?? 0) - (productPurchases[a.id] ?? 0);
        return 0;
      });

      setDisplayedProducts(filtered);
      setCurrentPage(1);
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
            const res = await fetch("http://localhost:8010/product-stats");
            if (!res.ok) return;
            const { stats } = await res.json();
            const map: Record<number, number> = {};
            for (const s of stats) map[s.product_id] = s.purchases;
            setProductPurchases(map);
          } catch (_) {}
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
          } catch (_) {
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
              .map((id: number) => allItems.find((p: any) => p.id === id))
              .filter(Boolean);
            setRecommendedProducts(recProducts);
          } catch (_) {}
        })();

      }, []);

      useEffect(() => {
        updateProducts();
      }, [products, viewCategory, viewCategoryCode, viewBrand, sortOrder, boostPrefs, productPurchases]);
  return (
    <>
      <div className="overlay" data-overlay></div>

      {/* HEADER */}
      <Header />

      {/* HERO */}
      <div className="store-hero">
        <div className="store-hero-text">
          <h1>DELL Tech Store</h1>
          <p>Laptops, desktops, monitors &amp; more - built for every need!</p>
        </div>
        <span className="store-hero-badge">⚡ Free shipping on orders over €500</span>
      </div>

      {/* MAIN */}
      <main>
        <div className="product-container">
          <div className="container">
            <div className="product-box">
              <div className="product-main">
                <div className="filter-bar">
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
                </div>

                {recommendedProducts.length > 0 && (
                <div style={{ marginBottom: '2rem' }}>
                  <h2 className="title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    Recommended for You
                    <span style={{ fontSize: 'var(--fs-9)', fontWeight: 'var(--weight-500)', background: '#0076CE', color: '#fff', padding: '2px 10px', borderRadius: '50px', letterSpacing: '0.5px' }}>
                      Based on your purchases
                    </span>
                  </h2>
                  <div className="product-grid">
                    {recommendedProducts.map((item, key) => (
                      <a className="showcase showcase-card" href={"viewProduct?id=" + item["id"]} key={key} id={`rec-${item["id"]}`} style={{ position: 'relative' }}>
                        <div className="showcase-banner">
                          <span className="showcase-badge" style={{ background: '#0076CE', color: '#fff', fontSize: 'var(--fs-11)', fontWeight: 'var(--weight-600)', padding: '3px 10px', borderRadius: 'var(--border-radius-sm)', position: 'absolute', top: 12, left: 12, zIndex: 3, textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                            Recommended
                          </span>
                          <img src={item["imageSrc"]} alt={item["name"]} className="product-img default" width={300} />
                          <img src={item["imageSrc"]} alt={item["name"]} className="product-img hover" width={300} />
                        </div>
                        <div className="showcase-content">
                          <span className="showcase-category" style={{ textTransform: 'capitalize' }}>{item["product_category"]}</span>
                          <h3>
                            <span className="showcase-title">{item["name"]}</span>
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
                    </a>
                    ))}
                  </div>
                  <h2 className="title" style={{ marginTop: '2rem' }}>All Products</h2>
                </div>
              )}

              <div className="product-grid">
                { displayedProducts.slice((currentPage - 1) * ITEMS_PER_PAGE, currentPage * ITEMS_PER_PAGE).map((item, key) => (
                  <a className="showcase showcase-card" href={"viewProduct?id="+item["id"]} key={key} id={`${item["id"]}`}>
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
                      <span className="showcase-category" id={`${item["id"]}`} style={{ textTransform: 'capitalize' }}>
                        {item["product_category"]}
                      </span>

                      <h3>
                        <span className="showcase-title" id={`${item["id"]}`}>
                          {item["name"]}
                        </span>
                      </h3>

                      <StarRating id={item["id"]} />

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
                  </a>))
                }
                </div>

              {/* Pagination */}
              {displayedProducts.length > ITEMS_PER_PAGE && (() => {
                const totalPages = Math.ceil(displayedProducts.length / ITEMS_PER_PAGE);
                return (
                  <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '0.4rem', padding: '2rem 0 1rem' }}>
                    <button
                      onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                      disabled={currentPage === 1}
                      style={{ padding: '6px 14px', borderRadius: 'var(--border-radius-sm)', border: '1px solid var(--cultured)', background: currentPage === 1 ? 'var(--cultured)' : 'var(--white)', color: currentPage === 1 ? 'var(--spanish-gray)' : 'var(--eerie-black)', cursor: currentPage === 1 ? 'default' : 'pointer', fontWeight: 'var(--weight-500)', fontSize: 'var(--fs-8)' }}
                    >
                      ‹ Prev
                    </button>

                    {Array.from({ length: totalPages }, (_, i) => i + 1).map(page => (
                      <button
                        key={page}
                        onClick={() => setCurrentPage(page)}
                        style={{ padding: '6px 12px', borderRadius: 'var(--border-radius-sm)', border: '1px solid', borderColor: page === currentPage ? '#0076CE' : 'var(--cultured)', background: page === currentPage ? '#0076CE' : 'var(--white)', color: page === currentPage ? '#fff' : 'var(--eerie-black)', cursor: 'pointer', fontWeight: page === currentPage ? 'var(--weight-600)' : 'var(--weight-400)', fontSize: 'var(--fs-8)', minWidth: 36 }}
                      >
                        {page}
                      </button>
                    ))}

                    <button
                      onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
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