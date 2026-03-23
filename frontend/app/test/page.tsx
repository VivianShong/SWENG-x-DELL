'use client'

import Image from "next/image";
import { useEffect, useState } from "react";

interface Product {
  id: number;
  name: string;
  imageSrc: string;
  [key: string]: string | number;
}

export default function Home() {
    const [products, setProducts] = useState<Product[]>([]);
    
      useEffect(() => {
        (async function () {
          const res = await fetch("/data/items.json");
          const data = await res.json();
          setProducts(data);
        })();
    
      }, []);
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
                placeholder="Enter your producct name..."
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

      {/* MAIN */}
      <main>
        <div className="product-container">
          <div className="container">
            <div className="product-box">
              <div className="product-main">
                <h2 className="title">New Products</h2>

                <div className="product-grid">
                { products.map((item, key) => (
                  <div className="showcase" key={key}>
                    <div className="showcase-banner">
                      <Image
                        src={item["imageSrc"]}
                        alt={item["name"]}
                        className="product-img default"
                        width={300}
                        height={300}
                      />
                      <Image
                        src={item["imageSrc"]}
                        alt={item["name"]}
                        className="product-img hover"
                        width={300}
                        height={300}
                      />

                    </div>

                    <div className="showcase-content">
                      <a href={"viewProduct?id="+item["id"]} className="showcase-category">
                        Product
                      </a>

                      <h3>
                        <a href={"viewProduct?id="+item["id"]} className="showcase-title">
                          {item["name"]}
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
                        <p className="price">{item["price"]}</p>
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