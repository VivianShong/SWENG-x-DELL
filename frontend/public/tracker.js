// frontend/public/tracker.js
console.log("[Tracker] Loaded");

(function () {

  function hasConsent() {
    return localStorage.getItem("cookieConsent") === "accepted";
  }

  async function init() {
    // Register energy event delegation immediately — before any async work —
    // so clicks are never missed while checkSessionCookies is in flight.
    document.addEventListener("click", (e) => {
      if (!hasConsent()) return;
      const target = e.target;
      if (!target || typeof target.closest !== 'function') return;
      const energyTarget = target.closest('[data-energy-event]');
      if (energyTarget) {
        sendEnergyEvent(energyTarget.dataset.energyEvent);
      }
    });

    await checkSessionCookies();

    sendEnergyEvent('page_load');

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
      productsData.forEach((item) => {
        if (item["id"] == parseInt(id)) {
          toReturn = item;
        }
      })
      return toReturn;
    }

    function getRecommendation() {
      const recOn = localStorage.getItem('recommendation_on');
      return recOn === 'false' ? 'off' : 'on';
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
        recommendation: getRecommendation(),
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

        const event = {
          event_time: new Date().toISOString(),
          event_type: "cart",
          product_id: parseInt(productId),
          category_code: productClicked["category_code"],
          product_category: productClicked["product_category"],
          brand: productClicked["brand"],
          price: productClicked["price"],
          recommendation: getRecommendation(),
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

        const event = {
          event_time: new Date().toISOString(),
          event_type: "buy",
          product_id: parseInt(productId),
          category_code: productClicked["category_code"],
          product_category: productClicked["product_category"],
          brand: productClicked["brand"],
          price: productClicked["price"],
          recommendation: getRecommendation(),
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

function parseUserSessionCookie() {
  const match = document.cookie.match(/(?:^|; )user_session=([^;]*)/);
  if (!match) return { userId: null, sessionId: null };
  const [userId, sessionId] = decodeURIComponent(match[1]).split(":", 2);
  return { userId: userId || null, sessionId: sessionId || null };
}

function sendEventToIngest(event) {
  const { userId, sessionId } = parseUserSessionCookie();
  console.log("[Ingest] Sending event:", event.event_type,
    "| session:", sessionId ?? "MISSING",
    "| user:", userId ?? "MISSING"
  );

  fetch("/api/events", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(event),
    credentials: 'include'
  }).then(res => {
    if (!res.ok) {
      console.error("[Ingest] Server rejected event:", event.event_type, "- HTTP", res.status);
    } else {
      console.log("[Ingest] Event accepted:", event.event_type, "- HTTP", res.status);
      if (window.SessionManager) {
        window.SessionManager.increment();
      }
    }
  }).catch(err => {
    console.error("[Ingest] Network error:", err);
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

  console.log("Checking session cookies...");

  try {
    const { userId, sessionId } = parseUserSessionCookie();

    // Cookie present — validate the session with the backend before doing anything
    if (userId && sessionId) {
      const res = await fetch('/api/check-session', { credentials: 'include' });
      if (res.ok) {
        const data = await res.json();
        if (data.status === 'active') {
          localStorage.setItem("user_session", sessionId);
          localStorage.setItem("user_id", userId);
          console.log("Already have active session cookies - skipping update.");
          return;
        }
      }
    }

    // Cookie missing or session invalid — create a new one, reusing the existing
    // user_id from localStorage so the user's history is preserved.
    const existingUserId = localStorage.getItem("user_id") || userId;
    const body = existingUserId ? { user_id: parseInt(existingUserId, 10) } : {};

    const newSessionRes = await fetch('/api/new-session', {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    const newSessionData = await newSessionRes.json();

    // Sync localStorage from the freshly set cookie
    const fresh = parseUserSessionCookie();
    if (fresh.sessionId) localStorage.setItem("user_session", fresh.sessionId);
    if (fresh.userId) localStorage.setItem("user_id", fresh.userId);

    console.log("New session fetched:", newSessionData.session_id);
  } catch (err) {
    console.error("[Tracker] Session check failed:", err);
  }
}

function sendEnergyEvent(eventType) {
  if (localStorage.getItem("cookieConsent") !== "accepted") {
    console.log("[Energy] Skipped (no consent):", eventType);
    return;
  }
  const recOn = localStorage.getItem('recommendation_on');
  const recommendation = recOn === 'false' ? 'off' : 'on';
  console.log("[Energy]", eventType, "| recommendation:", recommendation);
  sendEventToIngest({
    event_type: eventType,
    event_time: new Date().toISOString(),
    recommendation,
  });
}

if (typeof window !== 'undefined') {
  window.checkSessionCookies = checkSessionCookies;
  window.sendEnergyEvent = sendEnergyEvent;
}