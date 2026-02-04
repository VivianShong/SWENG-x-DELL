'use client'

import Image from "next/image";
import Link from "next/link";
import { useEffect, useState } from "react";

export default function Home() {
  const [products, setProducts] = useState([]);

  useEffect(() => {
    (async function () {
      const res = await fetch("/data/items.json");
      const data = await res.json();
      setProducts(data);
      console.log(data);
    })();

  }, []);

  return (
    <div className="flex min-h-screen items-center justify-center bg-zinc-50 font-sans dark:bg-black">
      <main className="flex min-h-screen w-full max-w-3xl flex-col items-center justify-between py-32 px-16 bg-white dark:bg-black sm:items-start">
        <div>
          {
            products.map((item, key) => <div key={key}><Link href={"viewProduct?id="+item["id"]}>{item["name"]}</Link><p>€{item["price"]}</p></div>)
          }
        </div>
      </main>
    </div>
  );
}
