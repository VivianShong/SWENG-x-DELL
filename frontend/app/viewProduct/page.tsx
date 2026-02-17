'use client'

import Image from "next/image";
import { useEffect, useState } from "react";
import { useSearchParams } from 'next/navigation';

export default function Home() {
  const searchParams = useSearchParams();
  const id:any = searchParams.get("id");

  const [productName, setProductName] = useState("");
  const [productPrice, setProductPrice] = useState(0);
  const [productDescription, setProductDescription] = useState("");
  const [productImageHref, setProductImageHref] = useState("");

  useEffect(() => {
      (async function () {
        const res = await fetch("/data/items.json");
        const data = await res.json();
        if (id!=null && id ) {
          console.log(data[id-1])
          setProductName(data[id-1]["name"]);
          setProductPrice(data[id-1]["price"]);
          setProductDescription(data[id-1]["description"]);
          setProductImageHref(data[id-1]["imageSrc"]);
        }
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
      <main>
        <div className="product-container">
          <div className="container">
            <div className="product-box">
              <div className="product-main">
                <h2 className="title">{productName}</h2>

                <div className="product-box">
                <div className="flex min-h-screen items-center justify-center bg-zinc-50 font-sans dark:bg-black">
                  <main className="flex min-h-screen w-full max-w-3xl flex-col items-center justify-between py-32 px-16 bg-white dark:bg-black sm:items-start">
                    <div>
                      {
                        
                        productImageHref!="" && <Image src={productImageHref} width={400} height={400}alt="product image"/>
                      }
                      <p className="text-2xl">{productName} - €{productPrice}</p><br></br> {/* Note from aidan: replace these br with proper css*/}
                      <p className="text-sm">{productDescription}</p>
                      <div className="shopping-button-div">
                      <button className="shopping-button-cart" id="addToCart">Add to Cart</button>
                      <button className="shopping-button-purchase" id="purchase">Purchase now</button>
                      </div>
                    </div>
                  </main>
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
