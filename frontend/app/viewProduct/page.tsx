'use client'

import Image from "next/image";
import { useEffect, useState } from "react";
import { useSearchParams } from 'next/navigation';

export default function Home() {
  const searchParams = useSearchParams();
  const id:any = searchParams.get("id");

  const [productName, setProductName] = useState("");
  const [productPrice, setProductPrice] = useState(0);
  const [productDescription, setProductDescription] = useState("");
  const [productImageHref, setProductImageHref] = useState("");

  useEffect(() => {
      (async function () {
        const res = await fetch("/data/items.json");
        const data = await res.json();
        if (id!=null && id ) {
          console.log(data[id-1])
          setProductName(data[id-1]["name"]);
          setProductPrice(data[id-1]["price"]);
          setProductDescription(data[id-1]["description"]);
          setProductImageHref(data[id-1]["imageSrc"]);
        }
      })();
  
    }, []);
  return (
    <div className="flex min-h-screen items-center justify-center bg-zinc-50 font-sans dark:bg-black">
      <main className="flex min-h-screen w-full max-w-3xl flex-col items-center justify-between py-32 px-16 bg-white dark:bg-black sm:items-start">
        <div>
          {
            
            productImageHref!="" && <Image src={productImageHref} width={400} height={400}alt="product image"/>
          }
          <p className="text-2xl">{productName} - €{productPrice}</p><br></br> {/* Note from aidan: replace these br with proper css*/}
          <p className="text-sm">{productDescription}</p>
        </div>
      </main>
    </div>
  );
}
