import "./globals.css";
import "../../public/assets/css/style-prefix.css";
import type { ReactNode } from "react";

export const metadata = {
  title: "Anon - eCommerce Website",
  description: "Anon ecommerce store",
};

export default function RootLayout({
  children,
}: {
  children: ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        {/* Ionicons */}
        <script
          type="module"
          src="https://unpkg.com/ionicons@5.5.2/dist/ionicons/ionicons.esm.js"
        />
        <script
          noModule
          src="https://unpkg.com/ionicons@5.5.2/dist/ionicons/ionicons.js"
        />
      </head>
      <body>{children}</body>
    </html>
  );
}