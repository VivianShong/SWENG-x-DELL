'use strict';

const modal = document.querySelector('[data-modal]');
const modalCloseBtn = document.querySelector('[data-modal-close]');
const modalCloseOverlay = document.querySelector('[data-modal-overlay]');

const modalCloseFunc = function () {
  modal.classList.add('closed');
};

if (modalCloseOverlay) {
  modalCloseOverlay.addEventListener('click', modalCloseFunc);
}

if (modalCloseBtn) {
  modalCloseBtn.addEventListener('click', modalCloseFunc);
}




const notificationToast = document.querySelector('[data-toast]');
const toastCloseBtn = document.querySelector('[data-toast-close]');

if (toastCloseBtn) {
  toastCloseBtn.addEventListener('click', function () {
    notificationToast.classList.add('closed');
  });
}




const mobileMenuOpenBtn = document.querySelectorAll('[data-mobile-menu-open-btn]');
const mobileMenu = document.querySelectorAll('[data-mobile-menu]');
const mobileMenuCloseBtn = document.querySelectorAll('[data-mobile-menu-close-btn]');
const overlay = document.querySelector('[data-overlay]');

for (let i = 0; i < mobileMenuOpenBtn.length; i++) {

  const mobileMenuCloseFunc = function () {
    mobileMenu[i].classList.remove('active');
    overlay.classList.remove('active');
  };

  mobileMenuOpenBtn[i].addEventListener('click', function () {
    mobileMenu[i].classList.add('active');
    overlay.classList.add('active');
  });

  mobileMenuCloseBtn[i].addEventListener('click', mobileMenuCloseFunc);
  overlay.addEventListener('click', mobileMenuCloseFunc);
}



const accordionBtn = document.querySelectorAll('[data-accordion-btn]');
const accordion = document.querySelectorAll('[data-accordion]');

for (let i = 0; i < accordionBtn.length; i++) {

  accordionBtn[i].addEventListener('click', function () {

    const clickedBtn = this.nextElementSibling.classList.contains('active');

    for (let j = 0; j < accordion.length; j++) {

      if (clickedBtn) break;

      if (accordion[j].classList.contains('active')) {
        accordion[j].classList.remove('active');
        accordionBtn[j].classList.remove('active');
      }
    }

    this.nextElementSibling.classList.toggle('active');
    this.classList.toggle('active');
  });
}




// Track Add To Cart buttons
const addToCartButtons = document.querySelectorAll('[data-add-to-cart]');

addToCartButtons.forEach(button => {
  button.addEventListener('click', function () {

    const productCard = button.closest('[data-product]');
    
    const productName = productCard?.querySelector('[data-product-name]')?.innerText || "Unknown Product";
    const productPrice = productCard?.querySelector('[data-product-price]')?.innerText || "0";

    if (window.trackEvent) {
      window.trackEvent("add_to_cart", {
        productName: productName,
        price: productPrice
      });
    }

  });
});


// Track Purchase / Checkout button
const purchaseButton = document.querySelector('[data-purchase]');

if (purchaseButton) {
  purchaseButton.addEventListener('click', function () {

    if (window.trackEvent) {
      window.trackEvent("purchase", {
        message: "User completed purchase"
      });
    }

  });
}