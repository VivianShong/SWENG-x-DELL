'use client'

import Image from "next/image";
import Link from "next/link";
import { useEffect, useState, Suspense } from "react";
import { useSearchParams } from 'next/navigation';
import Header from "@/components/Header";
import { addToCart } from "@/components/CartDrawer";
import { toggleFavourite, isFavourited } from "@/components/FavouritesDrawer";

function ProductDetail() {
  const searchParams = useSearchParams();
  const id: string | null = searchParams.get("id");

  const [productName, setProductName] = useState("");
  const [productPrice, setProductPrice] = useState(0);
  const [productDescription, setProductDescription] = useState("");
  const [productImageHref, setProductImageHref] = useState("");
  const [productCategoryCode, setProductCategoryCode] = useState("");
  const [productCategory, setProductCategory] = useState("");
  const [productBrand, setProductBrand] = useState("");
  const [cartFeedback, setCartFeedback] = useState(false);
  const [buyFeedback, setBuyFeedback] = useState(false);
  const [isFav, setIsFav] = useState(false);

  useEffect(() => {
    (async function () {
      const res = await fetch("/data/items.json");
      const data = await res.json();
      if (id != null && id) {
        const p = data[parseInt(id) - 1];
        setProductName(p["name"]);
        setProductPrice(p["price"]);
        setProductDescription(p["description"]);
        setProductImageHref(p["imageSrc"]);
        setProductCategoryCode(p["category_code"]);
        setProductCategory(p["product_category"]);
        setProductBrand(p["brand"]);
        setIsFav(isFavourited(parseInt(id)));
      }
    })();
  }, [id]);

  const handleAddToCart = () => {
    if (!id) return;
    addToCart({
      id: parseInt(id),
      name: productName,
      price: productPrice,
      imageSrc: productImageHref,
      category_code: productCategoryCode,
      product_category: productCategory,
      brand: productBrand,
      description: productDescription,
    });
    setCartFeedback(true);
    setTimeout(() => setCartFeedback(false), 2000);
  };

  const handleBuyNow = () => {
    setBuyFeedback(true);
    setTimeout(() => setBuyFeedback(false), 2500);
  };

  const handleToggleFav = () => {
    if (!id) return;
    const nowFav = toggleFavourite({
      id: parseInt(id), name: productName, price: productPrice,
      imageSrc: productImageHref, category_code: productCategoryCode,
      product_category: productCategory, brand: productBrand, description: productDescription,
    });
    setIsFav(nowFav);
  };

  return (
    <>
      <div className="overlay" data-overlay></div>
      <Header />

      <main>
        <div className="product-container">
          <div className="container">
            <div className="product-box">
              <div className="product-main">
                <h2 className="title">{productName}</h2>

                <div className="product-box">
                  <div style={{ padding: '2rem 0' }}>
                    <Link
                      href="/"
                      style={{
                        display: 'inline-flex', alignItems: 'center', gap: '0.3rem',
                        fontSize: 'var(--fs-8)', color: 'var(--sonic-silver)',
                        marginBottom: '1.5rem', textDecoration: 'none'
                      }}
                    >
                      ← Back to products
                    </Link>

                    <div style={{ display: 'flex', gap: '2.5rem', flexWrap: 'wrap', alignItems: 'flex-start' }}>
                      {productImageHref !== "" && (
                        <div style={{
                          flexShrink: 0, borderRadius: 'var(--border-radius-md)',
                          overflow: 'hidden', border: '1px solid var(--cultured)'
                        }}>
                          <Image src={productImageHref} width={380} height={380} alt="product image" style={{ display: 'block' }} />
                        </div>
                      )}

                      <div style={{ flex: 1, minWidth: 260 }}>
                        <p style={{
                          fontSize: 'var(--fs-8)', color: 'var(--salmon-pink)',
                          fontWeight: 'var(--weight-500)', textTransform: 'uppercase',
                          letterSpacing: '0.5px', marginBottom: '0.5rem'
                        }}>
                          Dell Tech Store
                        </p>
                        <h1 style={{
                          fontSize: 'var(--fs-1)', fontWeight: 'var(--weight-600)',
                          color: 'var(--eerie-black)', marginBottom: '0.75rem', lineHeight: 1.3
                        }}>
                          {productName}
                        </h1>
                        <p style={{
                          fontSize: 'var(--fs-2)', fontWeight: 'var(--weight-700)',
                          color: 'var(--eerie-black)', marginBottom: '1rem'
                        }}>
                          €{productPrice}
                        </p>
                        <p style={{
                          fontSize: 'var(--fs-7)', color: 'var(--sonic-silver)',
                          lineHeight: 1.7, marginBottom: '1.75rem'
                        }}>
                          {productDescription}
                        </p>

                        {/* Cart feedback */}
                        {cartFeedback && (
                          <div style={{
                            background: '#e8f5e9', color: '#2e7d32', borderRadius: 8,
                            padding: '0.6rem 1rem', marginBottom: '0.75rem',
                            fontWeight: 600, fontSize: 'var(--fs-8)',
                            display: 'inline-flex', alignItems: 'center', gap: '0.4rem'
                          }}>
                            ✓ Added to cart!
                          </div>
                        )}

                        {/* Buy feedback */}
                        {buyFeedback && (
                          <div style={{
                            background: '#e3f2fd', color: '#1565c0', borderRadius: 8,
                            padding: '0.6rem 1rem', marginBottom: '0.75rem',
                            fontWeight: 600, fontSize: 'var(--fs-8)',
                            display: 'inline-flex', alignItems: 'center', gap: '0.4rem'
                          }}>
                            ✓ Order placed!
                          </div>
                        )}

                        <div className="shopping-button-div" style={{ flexDirection: 'row', gap: '0.75rem', flexWrap: 'wrap' }}>
                          <button
                            className="shopping-button-cart"
                            id="addToCart"
                            onClick={handleAddToCart}
                            style={{ fontWeight: 'var(--weight-600)', fontSize: 'var(--fs-7)' }}
                          >
                            {cartFeedback ? '✓ Added!' : 'Add to Cart'}
                          </button>
                          <button
                            className="shopping-button-purchase"
                            id="purchase"
                            onClick={handleBuyNow}
                            style={{
                              background: 'var(--eerie-black)', color: 'var(--white)',
                              fontWeight: 'var(--weight-600)', fontSize: 'var(--fs-7)'
                            }}
                          >
                            {buyFeedback ? '✓ Ordered!' : 'Buy Now'}
                          </button>
                          <button
                            onClick={handleToggleFav}
                            title={isFav ? 'Remove from favourites' : 'Add to favourites'}
                            style={{
                              padding: '0.6rem 0.9rem', borderRadius: 'var(--border-radius-sm)',
                              border: `1.5px solid ${isFav ? '#e05' : 'var(--cultured)'}`,
                              background: isFav ? '#fff0f3' : 'transparent',
                              color: isFav ? '#e05' : 'var(--sonic-silver)',
                              fontSize: '1.2rem', cursor: 'pointer',
                              transition: 'all 0.2s', lineHeight: 1
                            }}
                          >
                            {isFav ? '♥' : '♡'}
                          </button>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </>
  );
}

export default function Home() {
  return (
    <Suspense fallback={null}>
      <ProductDetail />
    </Suspense>
  );
}
