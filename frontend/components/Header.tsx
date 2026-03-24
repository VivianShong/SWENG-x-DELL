'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'
import Image from 'next/image'
import CartDrawer, { getCart } from './CartDrawer'
import FavouritesDrawer, { getFavourites } from './FavouritesDrawer'
import ProfilePopover from './ProfilePopover'

export default function Header() {
  const [cartCount, setCartCount] = useState(0)
  const [favCount, setFavCount] = useState(0)
  const [cartOpen, setCartOpen] = useState(false)
  const [favOpen, setFavOpen] = useState(false)
  const [isDark, setIsDark] = useState(false)

  const updateCounts = () => {
    setCartCount(getCart().reduce((s, i) => s + i.quantity, 0))
    setFavCount(getFavourites().length)
  }

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    updateCounts()
    window.addEventListener('cartUpdated', updateCounts)
    window.addEventListener('favouritesUpdated', updateCounts)

    const saved = localStorage.getItem('theme')
    if (saved === 'dark') {
      document.documentElement.setAttribute('data-theme', 'dark')
      setIsDark(true)
    }

    return () => {
      window.removeEventListener('cartUpdated', updateCounts)
      window.removeEventListener('favouritesUpdated', updateCounts)
    }
  }, [])

  const toggleTheme = () => {
    const next = !isDark
    setIsDark(next)
    if (next) {
      document.documentElement.setAttribute('data-theme', 'dark')
      localStorage.setItem('theme', 'dark')
    } else {
      document.documentElement.removeAttribute('data-theme')
      localStorage.setItem('theme', 'light')
    }
  }

  return (
    <>
      <header>
        <div className="header-main">
          <div className="container">
            <Link href="/" className="header-logo">
              <Image src="/assets/images/logo/logo.svg" alt="Dell Tech Store logo" width={120} height={36} />
            </Link>

            <div className="header-search-container">
              <input type="search" name="search" className="search-field" placeholder="Enter your product name..." />
              <button className="search-btn">
                <ion-icon name="search-outline" suppressHydrationWarning></ion-icon>
              </button>
            </div>

            <div className="header-user-actions" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              {/* Dark mode toggle */}
              <label className="theme-toggle" title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}>
                <span>{isDark ? '🌙' : '☀️'}</span>
                <div className="theme-toggle-track" onClick={toggleTheme}>
                  <div className="theme-toggle-thumb" />
                </div>
              </label>

              {/* Profile */}
              <ProfilePopover isDark={isDark} />

              {/* Favourites */}
              <button className="action-btn" onClick={() => setFavOpen(true)} title="Favourites">
                <ion-icon name="heart-outline" suppressHydrationWarning></ion-icon>
                {favCount > 0 && <span className="count">{favCount}</span>}
              </button>

              {/* Cart */}
              <button className="action-btn" onClick={() => setCartOpen(true)} title="Cart">
                <ion-icon name="bag-handle-outline" suppressHydrationWarning></ion-icon>
                {cartCount > 0 && <span className="count">{cartCount}</span>}
              </button>
            </div>
          </div>
        </div>
      </header>

      <CartDrawer open={cartOpen} onClose={() => setCartOpen(false)} isDark={isDark} />
      <FavouritesDrawer open={favOpen} onClose={() => setFavOpen(false)} isDark={isDark} />
    </>
  )
}
