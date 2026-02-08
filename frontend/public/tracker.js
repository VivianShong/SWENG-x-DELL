// frontend/public/tracker.js
console.log("[Tracker] Loaded");

(function () {
  // Create or reuse a session ID
  let sessionId = localStorage.getItem("user_session");
  if (!sessionId) {
    sessionId = Math.random().toString(36).substring(2) + Math.random().toString(36).substring(2);
    localStorage.setItem("user_session", sessionId);
  }

  // Create or reuse a user ID
  let userId = localStorage.getItem("user_id");
  if (!userId) {
    userId = Math.floor(Math.random() * 1000000000);
    localStorage.setItem("user_id", userId);
  }

  function emitEvent(event) {
    console.log("[Tracker Event]", event);

    // Later this can POST to backend / Kafka
    // fetch("/api/events", {
    //   method: "POST",
    //   headers: { "Content-Type": "application/json" },
    //   body: JSON.stringify(event)
    // });
  }

  // Load products data
  let productsData = [];
  fetch("/data/items.json")
    .then(res => res.json())
    .then(data => {
      productsData = data;

      // Check if we're on a product page on load
      const urlParams = new URLSearchParams(window.location.search);
      const productId = urlParams.get("id");
      if (productId) {
        const product = productsData.find(p => p.id === parseInt(productId));
        if (product) {
          emitProductViewEvent(product);
        }
      }
    });

  // Emit product view event
  function emitProductViewEvent(product) {
    const event = {
      event_time: new Date().toISOString(),
      event_type: "view",
      product_id: product.id,
      category_code: product.category_code,
      product_details: {
        name: product.name,
        description: product.description
      },
      brand: product.brand,
      price: product.price,
      user_id: parseInt(userId),
      user_session: sessionId
    };
    sendEventToIngest(event);
    emitEvent(event);
  }

  // Capture product link clicks
  document.addEventListener("click", (e) => {
    const target = e.target;
    if (!target) return;

    // Check if clicked element is a link or inside a link
    const link = target.closest("a");
    if (link && link.href) {
      const url = new URL(link.href);

      // Check if it's a product view link
      if (url.pathname.includes("viewProduct")) {
        const productId = url.searchParams.get("id");

        // Emit click event with product context
        emitEvent({
          event_time: new Date().toISOString(),
          event_type: "button_press",
          user_session: sessionId,
          user_id: parseInt(userId),
          interaction: {
            type: "click",
            target: target.id || target.className || target.tagName,
            product_id: productId ? parseInt(productId) : null
          }
        });

        // Emit product view event
        if (productId && productsData.length > 0) {
          const product = productsData.find(p => p.id === parseInt(productId));
          if (product) {
            emitProductViewEvent(product);
          }
        }
      } else {
        // Track non-product link clicks
        emitEvent({
          event_time: new Date().toISOString(),
          event_type: "button_press",
          user_session: sessionId,
          user_id: parseInt(userId),
          interaction: {
            type: "click",
            target: target.id || target.className || target.tagName,
            url: url.pathname
          }
        });
      }
    }
  });

})();

function sendEventToIngest(event) {
  console.log("sending kafka event");
  fetch("http://localhost:8010/events", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(event)
  }).catch(err => {
    console.error("[Ingest Error]", err);
  });
}
