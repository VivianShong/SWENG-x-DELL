'use client'

import { useEffect, useRef, useState } from 'react'
import { getCart } from './CartDrawer'
import { getFavourites } from './FavouritesDrawer'

interface Props {
  isDark?: boolean
}

export default function ProfilePopover({ isDark = false }: Props) {
  const [open, setOpen] = useState(false)
  const [userId, setUserId] = useState<string | null>(null)
  const [cartCount, setCartCount] = useState(0)
  const [favCount, setFavCount] = useState(0)
  const ref = useRef<HTMLDivElement>(null)

  const bg     = isDark ? '#252930' : '#fff'
  const border = isDark ? '#2e3340' : '#e8e8e8'
  const text   = isDark ? '#e2e5ec' : '#1a1a1a'
  const sub    = isDark ? '#9099ad' : '#888'
  const divider = isDark ? '#2e3340' : '#f0f0f0'

  const refresh = () => {
    setCartCount(getCart().reduce((s, i) => s + i.quantity, 0))
    setFavCount(getFavourites().length)
  }

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setUserId(localStorage.getItem('user_id'))
    refresh()
    window.addEventListener('cartUpdated', refresh)
    window.addEventListener('favouritesUpdated', refresh)
    return () => {
      window.removeEventListener('cartUpdated', refresh)
      window.removeEventListener('favouritesUpdated', refresh)
    }
  }, [])

  // Close on outside click
  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', handler)
    return () => document.removeEventListener('mousedown', handler)
  }, [])

  const shortId = userId ? `#${userId.slice(-5)}` : '#—'
  const initial = 'G'

  return (
    <div ref={ref} style={{ position: 'relative' }}>
      <button className="action-btn" onClick={() => setOpen(o => !o)} title="Profile">
        <ion-icon name="person-outline" suppressHydrationWarning></ion-icon>
      </button>

      {open && (
        <div style={{
          position: 'absolute', top: 'calc(100% + 10px)', right: 0,
          width: 230, background: bg, border: `1px solid ${border}`,
          borderRadius: 12, boxShadow: '0 8px 30px rgba(0,0,0,0.14)',
          zIndex: 500, overflow: 'hidden'
        }}>
          {/* Avatar + name */}
          <div style={{ padding: '1rem 1.1rem 0.85rem', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div style={{
              width: 40, height: 40, borderRadius: '50%',
              background: 'linear-gradient(135deg, #0076CE, #00a3e0)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              color: '#fff', fontWeight: 700, fontSize: '1rem', flexShrink: 0
            }}>
              {initial}
            </div>
            <div>
              <p style={{ fontWeight: 700, fontSize: '0.9rem', color: text, margin: 0 }}>Guest User</p>
              <p style={{ fontSize: '0.75rem', color: sub, margin: 0 }}>ID {shortId}</p>
            </div>
          </div>

          <div style={{ height: 1, background: divider }} />

          {/* Stats */}
          <div style={{ display: 'flex', padding: '0.75rem 1.1rem', gap: '1rem' }}>
            <div style={{ textAlign: 'center', flex: 1 }}>
              <p style={{ fontWeight: 700, fontSize: '1.1rem', color: '#0076CE', margin: 0 }}>{cartCount}</p>
              <p style={{ fontSize: '0.7rem', color: sub, margin: 0 }}>In Cart</p>
            </div>
            <div style={{ width: 1, background: divider }} />
            <div style={{ textAlign: 'center', flex: 1 }}>
              <p style={{ fontWeight: 700, fontSize: '1.1rem', color: '#e05', margin: 0 }}>{favCount}</p>
              <p style={{ fontSize: '0.7rem', color: sub, margin: 0 }}>Saved</p>
            </div>
          </div>

          <div style={{ height: 1, background: divider }} />

          {/* Session info */}
          <div style={{ padding: '0.75rem 1.1rem' }}>
            <p style={{ fontSize: '0.72rem', color: sub, margin: 0, lineHeight: 1.6 }}>
              Browsing as a guest. Your cart and favourites are saved locally in your browser.
            </p>
          </div>
        </div>
      )}
    </div>
  )
}
