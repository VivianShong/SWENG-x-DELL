'use strict';

// Track Add To Cart clicks
const addToCartButtons = document.querySelectorAll('.add-cart-btn');

addToCartButtons.forEach(button => {
  button.addEventListener('click', function () {

    const productName = this.dataset.productName;

    console.log("🛒 ADD TO CART:", productName);

    // Example tracking payload
    const trackingData = {
      event: "add_to_cart",
      product: productName,
      timestamp: new Date().toISOString()
    };

    console.log("Tracking data:", trackingData);

    // OPTIONAL: Send to backend
    /*
    fetch("/api/track", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(trackingData)
    });
    */
  });
});


// Track Purchase button (if exists)
const purchaseButton = document.querySelector('.purchase-btn');

if (purchaseButton) {
  purchaseButton.addEventListener('click', function () {

    console.log("💳 PURCHASE EVENT");

    const trackingData = {
      event: "purchase",
      timestamp: new Date().toISOString()
    };

    console.log("Tracking data:", trackingData);
  });
}
