'use client'

import Image from "next/image";
import Link from "next/link";
import { useEffect, useState, Suspense } from "react";
import { useSearchParams } from 'next/navigation';
import Icon from "../../components/Icon";

function ProductContent() {
  const searchParams = useSearchParams();
  const idString = searchParams.get("id");
  const id = idString ? parseInt(idString, 10) : null;

  const [productName, setProductName] = useState("");
  const [productPrice, setProductPrice] = useState(0);
  const [productDescription, setProductDescription] = useState("");
  const [productImageHref, setProductImageHref] = useState("");

  useEffect(() => {
      (async function () {
        const res = await fetch("/data/items.json");
        const data = await res.json();
        if (id) {
          const product = data[id - 1];
          if (product) {
            setProductName(product["name"]);
            setProductPrice(product["price"]);
            setProductDescription(product["description"]);
            setProductImageHref(product["imageSrc"]);
          }
        }
      })();
  
    }, [id]);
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
      <main>
        <div className="product-container">
          <div className="container">
            <div className="product-box">
              <div className="product-main">
                <h2 className="title">{productName}</h2>

                <div className="product-box">
                <div style={{ padding: '2rem 0' }}>
                  <Link href="/" style={{ display: 'inline-flex', alignItems: 'center', gap: '0.3rem', fontSize: 'var(--fs-8)', color: 'var(--sonic-silver)', marginBottom: '1.5rem', textDecoration: 'none' }}>
                    ← Back to products
                  </Link>
                  <div style={{ display: 'flex', gap: '2.5rem', flexWrap: 'wrap', alignItems: 'flex-start' }}>
                    {productImageHref !== "" && (
                      <div style={{ flexShrink: 0, borderRadius: 'var(--border-radius-md)', overflow: 'hidden', border: '1px solid var(--cultured)' }}>
                        <Image src={productImageHref} width={380} height={380} alt="product image" style={{ display: 'block' }} />
                      </div>
                    )}
                    <div style={{ flex: 1, minWidth: 260 }}>
                      <p style={{ fontSize: 'var(--fs-8)', color: 'var(--salmon-pink)', fontWeight: 'var(--weight-500)', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: '0.5rem' }}>
                        Dell Tech Store
                      </p>
                      <h1 style={{ fontSize: 'var(--fs-1)', fontWeight: 'var(--weight-600)', color: 'var(--eerie-black)', marginBottom: '0.75rem', lineHeight: 1.3 }}>
                        {productName}
                      </h1>
                      <p style={{ fontSize: 'var(--fs-2)', fontWeight: 'var(--weight-700)', color: 'var(--eerie-black)', marginBottom: '1rem' }}>
                        €{productPrice}
                      </p>
                      <p style={{ fontSize: 'var(--fs-7)', color: 'var(--sonic-silver)', lineHeight: 1.7, marginBottom: '1.75rem' }}>
                        {productDescription}
                      </p>
                      <div className="shopping-button-div" style={{ flexDirection: 'row', gap: '0.75rem' }}>
                        <button className="shopping-button-cart" id="addToCart" style={{ fontWeight: 'var(--weight-600)', fontSize: 'var(--fs-7)' }}>
                          Add to Cart
                        </button>
                        <button className="shopping-button-purchase" id="purchase" style={{ background: 'var(--eerie-black)', color: 'var(--white)', fontWeight: 'var(--weight-600)', fontSize: 'var(--fs-7)' }}>
                          Buy Now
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
    <Suspense fallback={<div>Loading...</div>}>
      <ProductContent />
    </Suspense>
  );
}
