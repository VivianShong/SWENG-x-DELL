import type { Metadata } from "next";
import { Inter } from "next/font/google";
import Script from "next/script";
import "./globals.css";
import "../public/assets/css/style-prefix.css";
import "../public/assets/css/dark-mode.css";
import "../public/assets/css/beauty.css";
import CookieBanner from "@/components/CookieBanner";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Dell Tech Store",
  description: "Browse and purchase Dell & Alienware products",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <Script
          type="module"
          src="https://unpkg.com/ionicons@5.5.2/dist/ionicons/ionicons.esm.js"
        />
        <Script
          noModule
          src="https://unpkg.com/ionicons@5.5.2/dist/ionicons/ionicons.js"
        />
      </head>
      <body
        className={`${inter.variable} antialiased`}
      >
        {/* Session manager must load before tracker so SessionManager is available */}
        <Script src="/sessionManager.js" strategy="afterInteractive" />
        {/* Frontend event tracker */}
        <Script
          src="/tracker.js"
          strategy="afterInteractive"
        />

        {children}
        <CookieBanner />
      </body>
    </html>
  );
}
