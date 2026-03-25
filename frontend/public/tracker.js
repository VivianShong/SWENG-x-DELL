// frontend/public/tracker.js
console.log("[Tracker] Loaded");

(function () {

  function hasConsent() {
    return localStorage.getItem("cookieConsent") === "accepted";
  }

  function init() {
    // Create or reuse a session ID
    // let sessionId = localStorage.getItem("user_session");
    // if (!sessionId) {
    //   sessionId = Math.random().toString(36).substring(2) + Math.random().toString(36).substring(2);
    //   localStorage.setItem("user_session", sessionId);
    // }

    // Create or reuse a user ID
    // let userId = localStorage.getItem("user_id");
    // if (!userId) {
    //   userId = Math.floor(Math.random() * 1000000000);
    //   localStorage.setItem("user_id", userId);
    // }

    // console.log("[Tracker] Consent granted, tracking started", { userId, sessionId });

    checkSessionCookies()

    function emitEvent(event) {
      console.log("[Tracker Event]", event);
    }

    // Load products data
    let productsData = [];
    fetch("/data/items.json")
      .then(res => res.json())
      .then(data => {
        productsData = data;

        const urlParams = new URLSearchParams(window.location.search);
        const productId = urlParams.get("id");

        if (productId) {
          const product = productsData.find(p => p.id === parseInt(productId));
          if (product) {
            emitProductViewEvent(product);
          }
        }
      });

    function getProductById(id) {
      toReturn = null;
      productsData.forEach((item, index) => {
        if (item["id"] == parseInt(id)) {
          toReturn = item;
        }
      })
      return toReturn;
    }

    function emitProductViewEvent(product) {
      const event = {
        event_time: new Date().toISOString(),
        event_type: "view",
        product_id: product.id,
        category_code: product.category_code,
        product_category: product.product_category,
        brand: product.brand,
        price: product.price,
        product_details: {
          name: product.name,
          description: product.description
        },
        // user_id: parseInt(userId),
        // user_session: sessionId
      };

      sendEventToIngest(event);
      emitEvent(event);
    }

    // Track link clicks (existing behaviour)
    document.addEventListener("click", (e) => {
      if (!hasConsent()) return;

      const target = e.target;
      if (!target) return;

      const link = target.closest("a");

      if (link && link.href) {

        const url = new URL(link.href);

        if (url.pathname.includes("viewProduct")) {

          const productId = url.searchParams.get("id");

          var productClicked = getProductById(parseInt(productId));

          emitEvent({
            event_time: new Date().toISOString(),
            event_type: "button_press",
            // user_session: sessionId,
            // user_id: parseInt(userId),
            interaction: {
              type: "click",
              target: target.id || target.className || target.tagName,
              product_id: productId ? parseInt(productId) : null
            },
            product_details: {
              name: productClicked["name"],
              description: productClicked["description"],
              price: productClicked["price"],
              brand: productClicked["brand"],
              category: productClicked["product_category"],
              category_code: productClicked["category_code"]
            }
          });

          if (productId && productsData.length > 0) {
            const product = productsData.find(p => p.id === parseInt(productId));
            if (product) emitProductViewEvent(product);
          }

        } else {

          emitEvent({
            event_time: new Date().toISOString(),
            event_type: "button_press",
            // user_session: sessionId,
            // user_id: parseInt(userId),
            interaction: {
              type: "click",
              target: target.id || target.className || target.tagName,
              url: url.pathname
            }
          });

        }
      }

    });


    // 🛒 ADD TO CART + 💳 PURCHASE TRACKING
    document.addEventListener("click", (e) => {
      if (!hasConsent()) return;

      const target = e.target;
      if (!target) return;

      // ADD TO CART
      const cartBtn = target.closest(".shopping-button-cart");
      const urlParams = new URLSearchParams(window.location.search);
      const productId = urlParams.get("id");

      var productClicked = getProductById(parseInt(productId));

      if (cartBtn) {

        const pid = cartBtn.dataset.productId
          ? parseInt(cartBtn.dataset.productId)
          : null;

        const event = {
          event_time: new Date().toISOString(),
          event_type: "cart",
          product_id: parseInt(productId),
          category_code: productClicked["category_code"],
          product_category: productClicked["product_category"],
          brand: productClicked["brand"],
          price: productClicked["price"],
          // user_id: parseInt(userId),
          // user_session: sessionId,
          product_details: {
              name: productClicked["name"],
              description: productClicked["description"],
            }
        };

        sendEventToIngest(event);
        emitEvent(event);
        return;
      }

      // PURCHASE
      const buyBtn = target.closest(".shopping-button-purchase");

      if (buyBtn) {

        const pid = buyBtn.dataset.productId
          ? parseInt(buyBtn.dataset.productId)
          : null;

        const event = {
          event_time: new Date().toISOString(),
          event_type: "buy",
          product_id: parseInt(productId),
          category_code: productClicked["category_code"],
          product_category: productClicked["product_category"],
          brand: productClicked["brand"],
          price: productClicked["price"],
          // user_id: parseInt(userId),
          // user_session: sessionId,
          product_details: {
              name: productClicked["name"],
              description: productClicked["description"],
            }
        };

        sendEventToIngest(event);
        emitEvent(event);
        return;
      }

    });
  }

  // ── Bootstrap ───────────────────────────────────────────────────────────────

  if (hasConsent()) {
    init();
  } else {
    console.log("[Tracker] Waiting for consent...");
    window.addEventListener("consentGranted", function onConsent() {
      window.removeEventListener("consentGranted", onConsent);
      init();
    });

    window.addEventListener("consentDeclined", function onDecline() {
      window.removeEventListener("consentDeclined", onDecline);
      // localStorage.removeItem("user_session");
      // localStorage.removeItem("user_id");
      console.log("[Tracker] Consent declined, tracking disabled");
    });
  }

})();

function sendEventToIngest(event) {
  console.log("sending kafka event"); 

  fetch("http://localhost:8010/events", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(event),
    credentials: 'include'
  }).catch(err => {
    console.error("[Ingest Error]", err);
  });
}

// TODO: add interval call?
/**
 * Check if session cookies are present, if not, fetch new ones from the backend. This is needed to ensure that we have the necessary cookies for tracking events, without forcing users to accept cookies just to get a session.
 */
async function checkSessionCookies() {
  const cookieConsent = localStorage.getItem('cookieConsent');
  if (!cookieConsent) {
    console.log("No cookie consent found, skipping session cookie check.");
    return;
  }

  console.log("Checking session cookies...")

  const res = await fetch('http://localhost:8010/check-session', {
    credentials: 'include'
  });
  const data = await res.json();

  if (data.status != "active") {
    await fetch('http://localhost:8010/new-session', { method: 'POST', credentials: 'include' });
    console.log("New session cookies fetched.")
  } else {
    console.log("Already have active session cookies - skipping update.");
  }
}