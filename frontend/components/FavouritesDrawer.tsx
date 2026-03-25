'use client'

import { useEffect, useState } from 'react'
import Image from 'next/image'
import { addToCart } from './CartDrawer'

export type FavItem = {
  id: number
  name: string
  price: number
  imageSrc: string
  category_code: string
  product_category: string
  brand: string
  description: string
}

export function getFavourites(): FavItem[] {
  if (typeof window === 'undefined') return []
  try { return JSON.parse(localStorage.getItem('favourites') || '[]') } catch { return [] }
}

export function saveFavourites(items: FavItem[]) {
  localStorage.setItem('favourites', JSON.stringify(items))
  window.dispatchEvent(new Event('favouritesUpdated'))
}

export function toggleFavourite(product: FavItem): boolean {
  const favs = getFavourites()
  const idx = favs.findIndex(f => f.id === product.id)
  if (idx >= 0) {
    favs.splice(idx, 1)
    saveFavourites(favs)
    return false
  } else {
    favs.push(product)
    saveFavourites(favs)
    return true
  }
}

export function isFavourited(id: number): boolean {
  return getFavourites().some(f => f.id === id)
}

interface Props {
  open: boolean
  onClose: () => void
  isDark?: boolean
}

export default function FavouritesDrawer({ open, onClose, isDark = false }: Props) {
  const [favs, setFavs] = useState<FavItem[]>([])
  const [addedAll, setAddedAll] = useState(false)
  const [addedId, setAddedId] = useState<number | null>(null)

  const bg      = isDark ? '#252930' : '#fff'
  const surface = isDark ? '#1c1f26' : '#fafafa'
  const border  = isDark ? '#2e3340' : '#f0f0f0'
  const text    = isDark ? '#e2e5ec' : 'var(--eerie-black)'
  const subtext = isDark ? '#9099ad' : 'var(--sonic-silver)'
  const itemBg  = isDark ? '#2e3340' : '#eee'

  const refresh = () => setFavs(getFavourites())

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    refresh()
    window.addEventListener('favouritesUpdated', refresh)
    return () => window.removeEventListener('favouritesUpdated', refresh)
  }, [])

  const remove = (id: number) => saveFavourites(favs.filter(f => f.id !== id))

  const addAllToCart = () => {
    favs.forEach(f => addToCart(f))
    setAddedAll(true)
    setTimeout(() => setAddedAll(false), 2500)
  }

  if (!open) return null

  return (
    <>
      <div onClick={onClose} style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.4)', zIndex: 999 }} />
      <div style={{
        position: 'fixed', top: 0, right: 0, height: '100vh', width: 400,
        maxWidth: '100vw', background: bg, zIndex: 1000,
        display: 'flex', flexDirection: 'column',
        boxShadow: '-4px 0 32px rgba(0,0,0,0.18)'
      }}>
        {/* Header */}
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '1.25rem 1.5rem', borderBottom: `1px solid ${border}` }}>
          <h2 style={{ fontSize: '1.1rem', fontWeight: 700, color: text, margin: 0, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            ♡ Favourites
            {favs.length > 0 && <span style={{ fontWeight: 400, fontSize: '0.85rem', color: subtext }}>({favs.length})</span>}
          </h2>
          <button onClick={onClose} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: '1.3rem', color: subtext }}>✕</button>
        </div>

        {/* List */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '0.75rem 1.5rem' }}>
          {addedAll && (
            <div style={{ background: '#e8f5e9', color: '#2e7d32', borderRadius: 8, padding: '0.75rem 1rem', marginBottom: '1rem', fontWeight: 600, fontSize: '0.9rem' }}>
              ✓ All items added to cart!
            </div>
          )}
          {favs.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '4rem 0', color: subtext }}>
              <div style={{ fontSize: '3rem', marginBottom: '0.75rem' }}>♡</div>
              <p style={{ fontWeight: 500, fontSize: '0.95rem' }}>No favourites yet</p>
              <p style={{ fontSize: '0.85rem', marginTop: '0.25rem' }}>Hit the heart on any product page</p>
            </div>
          ) : (
            favs.map(item => (
              <div key={item.id} style={{ display: 'flex', gap: '0.75rem', alignItems: 'center', padding: '0.85rem 0', borderBottom: `1px solid ${border}` }}>
                <a href={`/viewProduct?id=${item.id}`} style={{ flexShrink: 0 }}>
                  <Image src={item.imageSrc} alt={item.name} width={60} height={60}
                    style={{ borderRadius: 8, objectFit: 'cover', border: `1px solid ${itemBg}`, display: 'block' }} />
                </a>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <a href={`/viewProduct?id=${item.id}`} style={{ textDecoration: 'none' }}>
                    <p style={{ fontSize: '0.85rem', fontWeight: 600, color: text, margin: '0 0 2px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                      {item.name}
                    </p>
                  </a>
                  <p style={{ fontSize: '0.75rem', color: subtext, margin: '0 0 6px', textTransform: 'capitalize' }}>
                    {item.brand} · {item.product_category}
                  </p>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <span style={{ fontSize: '0.9rem', fontWeight: 700, color: '#0076CE' }}>€{item.price.toFixed(2)}</span>
                    <button onClick={() => {
                        addToCart(item);
                        setAddedId(item.id);
                        setTimeout(() => setAddedId(null), 1500);
                      }} style={{
                        fontSize: '0.75rem', padding: '3px 10px', borderRadius: 6,
                        border: `1px solid ${addedId === item.id ? '#2e7d32' : '#0076CE'}`,
                        background: addedId === item.id ? '#e8f5e9' : 'transparent',
                        color: addedId === item.id ? '#2e7d32' : '#0076CE',
                        cursor: 'pointer', fontWeight: 600,
                        transition: 'all 0.2s'
                      }}>
                      {addedId === item.id ? '✓ Added' : '+ Cart'}
                    </button>
                  </div>
                </div>
                <button onClick={() => remove(item.id)}
                  style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#ccc', fontSize: '1rem', flexShrink: 0 }}
                  onMouseEnter={e => (e.currentTarget.style.color = '#e53e3e')}
                  onMouseLeave={e => (e.currentTarget.style.color = '#ccc')}>
                  ✕
                </button>
              </div>
            ))
          )}
        </div>

        {/* Footer */}
        {favs.length > 0 && (
          <div style={{ padding: '1.25rem 1.5rem', borderTop: `1px solid ${border}`, background: surface }}>
            <button onClick={addAllToCart} style={{
              width: '100%', padding: '0.85rem', borderRadius: 8, border: 'none',
              background: isDark ? '#0076CE' : '#1a1a1a', color: '#fff',
              fontWeight: 700, fontSize: '0.95rem', cursor: 'pointer'
            }}>
              Add All to Cart ({favs.length} {favs.length === 1 ? 'item' : 'items'})
            </button>
          </div>
        )}
      </div>
    </>
  )
}
