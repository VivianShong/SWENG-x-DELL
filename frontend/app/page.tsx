'use client'

import { useEffect, useState } from "react";

export default function Home() {
    const [products, setProducts] = useState([]);
    const [categories, setCategories] = useState<any>([]);
    const [viewCategory, setViewCategory] = useState('all');
    const [displayedProducts, setDisplayedProducts] = useState([]);

    const updateProducts = () => {
      console.log(viewCategory);
      if (viewCategory == 'all') setDisplayedProducts(products);
      else {
        var tempList: any = [];
        products.forEach((value, index) => {
          if (value["product_category"] == viewCategory) tempList.push(value);
        });
        setDisplayedProducts(tempList);
      }
    }

    const handleChange = (event: React.ChangeEvent<HTMLSelectElement>) => {
      setViewCategory(event.target.value);
    }

      useEffect(() => {
        (async function () {
          const res = await fetch("/data/items.json");
          const data = await res.json();
          setProducts(data);
          console.log(data);
        })();

        // fetch categories
        ( async function () {
          const res = await fetch("/data/metadata.json");
          const data = await res.json();
          var categoriesToAdd = ['all'].concat(data["categories"])
          setCategories(categoriesToAdd);
          console.log(categoriesToAdd);
        })();
    
      }, []);

      useEffect(() => {
        updateProducts();
      }, [products, viewCategory]);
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
                <h2 className="title">Filter by category: <select onChange={handleChange} name="selection" id="selection">
                  {
                    categories.map((item: any, key: any) => (
                      <option key={key} value={item}>{item}</option>
                    ))
                  }  
                </select></h2>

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