// frontend/public/tracker.js
console.log("[Tracker] Loaded");

(function () {
  // Create or reuse a session ID
  let sessionId = localStorage.getItem("user_session");
  if (!sessionId) {
    sessionId = Math.random().toString(36).substring(2);
    localStorage.setItem("user_session", sessionId);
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

  // Capture button clicks (event delegation)
  document.addEventListener("click", (e) => {
    const target = e.target;
    if (!target) return;

    emitEvent({
      event_time: new Date().toISOString(),
      event_type: "button_press",
      user_session: sessionId,
      interaction: {
        type: "click",
        target: target.id// || target.className || target.tagName
      }
    });
  });

  // Capture hover duration
  document.addEventListener("mouseover", (e) => {
    const target = e.target;
    const startTime = Date.now();

    function onMouseOut() {
      const duration = Date.now() - startTime;

      emitEvent({
        event_time: new Date().toISOString(),
        event_type: "interaction",
        user_session: sessionId,
        interaction: {
          type: "mouse_hover",
          target: target.tagName,
          duration_ms: duration
        }
      });

      target.removeEventListener("mouseout", onMouseOut);
    }

    target.addEventListener("mouseout", onMouseOut);
  });
})();
