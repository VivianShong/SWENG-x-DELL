
//get the button from the html code

const button = document.getElementById("generateTraffic");


//mock event data (from events pdf)
// the data

const mockEvents = [

{
  persona: "Gamer",
    event_time: "2024-01-22T08:30:00Z",
    event_type: "view",
    user_id: 1001,
    user_session: "session_gamer_001",
    product: {
      category: "computers.components",
      brand: "Nvidia",
      price: 899

} ,

interaction: {
      type: "page_load"
    }
  },

  {
    persona: "Student",
    event_time: "2024-01-22T09:17:00Z",
    event_type: "button_press",
    user_id: 2002,
    user_session: "session_student_002",
    product: {
      category: "computers.laptop",
      brand: "Acer",
      price: 450
    },
    interaction: {
      type: "click",
      target: "add_to_cart"
    }
  },

{
    persona: "Driver (Rage Clicker)",
    event_time: "2024-01-22T10:00:16Z",
    event_type: "interaction",
    user_id: 3003,
    user_session: "session_driver_003",
    product: {
      category: "auto.accessories",
      brand: "Bosch",
      price: 45
    },
    interaction: {
      type: "rage_click",
      clicks_detected: 6
    }
  },

  {
    persona: "Window Shopper",
    event_time: "2024-01-22T11:04:00Z",
    event_type: "button_press",
    user_id: 4004,
    user_session: "session_shopper_004",
    product: {
      category: "home.garden",
      brand: "GardenPro",
      price: 45
    },

    interaction: {
      type: "click",
      target: "add_to_cart"
    }
  },

  {
    persona: "Whale (Rich User)",
    event_time: "2024-01-22T12:00:20Z",
    event_type: "button_press",
    user_id: 5005,
    user_session: "session_whale_005",
    product: {
      category: "electronics.smartphone",
      brand: "Apple",
      price: 2500
    },
    interaction: {
      type: "confirm_purchase"
    }
  }
];


//click event

button.addEventListener("click", () => {
  console.clear();
  console.log("🚦 Generating Mock Traffic Data...\n");

  mockEvents.forEach((event, index) => {
    console.log(`Event ${index + 1}:`, event);
  });

  console.log("\n✅ Mock data generation complete.");
});