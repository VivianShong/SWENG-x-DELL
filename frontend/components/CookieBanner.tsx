'use client';

import { useState, useEffect } from 'react';
// import { checkSessionCookies } from '../public/tracker.js';

declare global {
  interface Window {
    checkSessionCookies: () => Promise<void>;
  }
}

export default function CookieBanner() {
  const [showBanner, setShowBanner] = useState(false);

  useEffect(() => {
    // Check if user has already accepted cookies
    const cookieConsent = localStorage.getItem('cookieConsent');
    if (!cookieConsent) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setShowBanner(true);
    }
  }, []);

  const handleAccept = () => {
    localStorage.setItem('cookieConsent', 'accepted');
    setShowBanner(false);
    window.dispatchEvent(new Event('consentGranted'));
  };

  const handleDecline = () => {
    localStorage.setItem('cookieConsent', 'declined');
    setShowBanner(false);
    window.dispatchEvent(new Event('consentDeclined'));
  };

  if (!showBanner) {
    return null;
  }

  return (
    <>
      {/* Backdrop — blocks all interaction with the page beneath */}
      <div className="fixed inset-0 z-40 bg-black/50" aria-hidden="true" />

      <div className="fixed bottom-0 left-0 right-0 z-50 bg-gray-900 dark:bg-gray-950 border-t-4 border-blue-500 shadow-2xl">
      <div className="max-w-7xl mx-auto px-6 sm:px-8 lg:px-12 py-8">
        <div className="flex flex-col items-center text-center gap-6">
          <div className="space-y-3">
            <h2 className="text-2xl sm:text-3xl font-bold text-white">
              🍪 Cookie Notice
            </h2>
            <p className="text-base sm:text-lg text-gray-300 max-w-3xl">
              We use cookies to enhance your browsing experience, analyze site traffic,
              and personalize content. By clicking &quot;Accept&quot;, you consent to our use of cookies.
            </p>
          </div>
          <div className="flex flex-col sm:flex-row gap-4 w-full sm:w-auto">
            <button
              onClick={handleDecline}
              className="px-8 py-4 text-lg font-semibold text-white bg-gray-700 hover:bg-gray-600 rounded-lg transition-all shadow-lg hover:shadow-xl transform hover:scale-105"
            >
              Decline
            </button>
            <button
              onClick={handleAccept}
              className="px-8 py-4 text-lg font-semibold text-white bg-blue-600 hover:bg-blue-500 rounded-lg transition-all shadow-lg hover:shadow-xl transform hover:scale-105"
            >
              Accept Cookies
            </button>
          </div>
        </div>
      </div>
    </div>
    </>
  );
}
