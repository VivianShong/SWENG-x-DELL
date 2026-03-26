// sessionManager.js — tracks per-session event count and enforces thresholds
// before persona/cluster-dependent features are activated.
//
// Usage (from tracker.js or any script):
//   SessionManager.increment()          — call after each event is sent
//   SessionManager.hasEnoughEvents()    — returns true once MIN_EVENTS reached
//   SessionManager.getCount()           — current event count this session
//   SessionManager.reset()              — clear count (e.g. on new session)
//
// When the threshold is first crossed, a 'sessionReady' CustomEvent is
// dispatched on window so other modules can react without polling.

(function () {
  // Minimum events before we consider the session "rich enough" for
  // persona assignment and cluster-based recommendations.
  var MIN_EVENTS = 10;

  var STORAGE_KEY = "session_event_count";

  function getCount() {
    return parseInt(localStorage.getItem(STORAGE_KEY) || "0", 10);
  }

  function setCount(n) {
    localStorage.setItem(STORAGE_KEY, String(n));
  }

  // Call this every time an event is successfully sent to the ingest API.
  // Returns the new count.
  function increment() {
    var prev = getCount();
    var next = prev + 1;
    setCount(next);

    console.log("[SessionManager] Event count:", next, "/ threshold:", MIN_EVENTS);

    // Fire the sessionReady event exactly once — when crossing the threshold.
    if (prev < MIN_EVENTS && next >= MIN_EVENTS) {
      console.log("[SessionManager] Threshold reached — session is ready for persona/cluster assignment");
      window.dispatchEvent(
        new CustomEvent("sessionReady", {
          detail: { count: next, threshold: MIN_EVENTS },
        })
      );
    }

    return next;
  }

  // Returns true if the user has accumulated enough events for reliable
  // persona/cluster assignment.
  function hasEnoughEvents(threshold) {
    return getCount() >= (threshold !== undefined ? threshold : MIN_EVENTS);
  }

  // Reset the counter — call when a new user_session is created.
  function reset() {
    localStorage.removeItem(STORAGE_KEY);
    console.log("[SessionManager] Event count reset");
  }

  // Expose on window so tracker.js and page components can import without bundling.
  window.SessionManager = {
    increment: increment,
    hasEnoughEvents: hasEnoughEvents,
    getCount: getCount,
    reset: reset,
    MIN_EVENTS: MIN_EVENTS,
  };

  console.log(
    "[SessionManager] Loaded — current count:",
    getCount(),
    "| threshold:",
    MIN_EVENTS,
    "| ready:",
    hasEnoughEvents()
  );
})();