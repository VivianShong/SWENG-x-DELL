export default function Home() {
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
                  <div className="showcase">
                    <div className="showcase-banner">
                      <img
                        src="/assets/images/products/shorts-1.jpg"
                        alt="Better Basics French Terry Sweatshorts"
                        className="product-img default"
                        width={300}
                      />
                      <img
                        src="/assets/images/products/shorts-2.jpg"
                        alt="Better Basics French Terry Sweatshorts"
                        className="product-img hover"
                        width={300}
                      />

                      <p className="showcase-badge angle black">sale</p>
                    </div>

                    <div className="showcase-content">
                      <a href="#" className="showcase-category">
                        shorts
                      </a>

                      <h3>
                        <a href="#" className="showcase-title">
                          Better Basics French Terry Sweatshorts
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
                        <p className="price">$78.00</p>
                        <del>$85.00</del>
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