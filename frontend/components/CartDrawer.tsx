'use client'

import { useEffect, useState } from 'react'
import Image from 'next/image'

export type CartItem = {
  id: number
  name: string
  price: number
  imageSrc: string
  quantity: number
  category_code: string
  product_category: string
  brand: string
  description: string
}

export function getCart(): CartItem[] {
  if (typeof window === 'undefined') return []
  try {
    return JSON.parse(localStorage.getItem('cart') || '[]')
  } catch {
    return []
  }
}

export function saveCart(items: CartItem[]) {
  localStorage.setItem('cart', JSON.stringify(items))
  window.dispatchEvent(new Event('cartUpdated'))
}

export function addToCart(product: Omit<CartItem, 'quantity'>) {
  const cart = getCart()
  const existing = cart.find(i => i.id === product.id)
  if (existing) {
    existing.quantity += 1
  } else {
    cart.push({ ...product, quantity: 1 })
  }
  saveCart(cart)
}

interface Props {
  open: boolean
  onClose: () => void
  isDark?: boolean
}

export default function CartDrawer({ open, onClose, isDark = false }: Props) {
  const bg      = isDark ? '#252930' : '#fff'
  const surface = isDark ? '#1c1f26' : '#fafafa'
  const border  = isDark ? '#2e3340' : '#f0f0f0'
  const text     = isDark ? '#e2e5ec' : 'var(--eerie-black)'
  const subtext  = isDark ? '#9099ad' : 'var(--sonic-silver)'
  const itemBg  = isDark ? '#2e3340' : '#eee'
  const btnBg   = isDark ? '#333845' : '#f9f9f9'
  const btnBorder = isDark ? '#3a3f4d' : '#ddd'
  const [cart, setCart] = useState<CartItem[]>([])
  const [purchased, setPurchased] = useState(false)
  const [loading, setLoading] = useState(false)

  const refresh = () => setCart(getCart())

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    refresh()
    window.addEventListener('cartUpdated', refresh)
    return () => window.removeEventListener('cartUpdated', refresh)
  }, [])

  const updateQty = (id: number, delta: number) => {
    const updated = cart
      .map(i => i.id === id ? { ...i, quantity: i.quantity + delta } : i)
      .filter(i => i.quantity > 0)
    saveCart(updated)
  }

  const remove = (id: number) => saveCart(cart.filter(i => i.id !== id))

  const total = cart.reduce((sum, i) => sum + i.price * i.quantity, 0)
  const totalQty = cart.reduce((sum, i) => sum + i.quantity, 0)

  const purchaseAll = async () => {
    setLoading(true)
    // const userId = localStorage.getItem('user_id')
    // const userSession = localStorage.getItem('user_session')

    for (const item of cart) {
      const event = {
        event_time: new Date().toISOString(),
        event_type: 'buy',
        product_id: item.id,
        category_code: item.category_code,
        product_category: item.product_category,
        brand: item.brand,
        price: item.price,
        // user_id: parseInt(userId || '0'),
        // user_session: userSession || '',
        product_details: { name: item.name, description: item.description }
      }
      try {
        await fetch('/api/events', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(event),
          credentials: 'include',
        })
      } catch {}
    }

    saveCart([])
    setLoading(false)
    setPurchased(true)
    setTimeout(() => setPurchased(false), 4000)
  }

  if (!open) return null

  return (
    <>
      {/* Backdrop */}
      <div
        onClick={onClose}
        style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.4)', zIndex: 999 }}
      />

      {/* Drawer panel */}
      <div style={{
        position: 'fixed', top: 0, right: 0, height: '100vh', width: 420,
        maxWidth: '100vw', background: bg, zIndex: 1000,
        display: 'flex', flexDirection: 'column',
        boxShadow: '-4px 0 32px rgba(0,0,0,0.18)'
      }}>

        {/* Header */}
        <div style={{
          display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          padding: '1.25rem 1.5rem', borderBottom: `1px solid ${border}`
        }}>
          <h2 style={{ fontSize: '1.1rem', fontWeight: 700, color: text, margin: 0 }}>
            Your Cart{' '}
            {totalQty > 0 && (
              <span style={{ fontWeight: 400, fontSize: '0.85rem', color: 'var(--sonic-silver)' }}>
                ({totalQty} {totalQty === 1 ? 'item' : 'items'})
              </span>
            )}
          </h2>
          <button
            onClick={onClose}
            style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: '1.3rem', color: subtext, lineHeight: 1, padding: '0.25rem' }}
          >
            ✕
          </button>
        </div>

        {/* Items list */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '0.75rem 1.5rem' }}>
          {purchased && (
            <div style={{
              background: '#e8f5e9', color: '#2e7d32', borderRadius: 8,
              padding: '0.85rem 1rem', marginBottom: '1rem', fontWeight: 600, fontSize: '0.9rem',
              display: 'flex', alignItems: 'center', gap: '0.5rem'
            }}>
              ✓ Order placed! Thank you for your purchase.
            </div>
          )}

          {cart.length === 0 ? (
            <div style={{ textAlign: 'center', padding: '4rem 0', color: subtext }}>
              <div style={{ fontSize: '3.5rem', marginBottom: '0.75rem' }}>🛒</div>
              <p style={{ fontSize: '0.95rem', fontWeight: 500 }}>Your cart is empty</p>
              <p style={{ fontSize: '0.85rem', marginTop: '0.25rem' }}>Add some products to get started</p>
            </div>
          ) : (
            cart.map(item => (
              <div key={item.id} style={{
                display: 'flex', gap: '0.75rem', alignItems: 'flex-start',
                padding: '0.9rem 0', borderBottom: `1px solid ${border}`
              }}>
                <Image
                  src={item.imageSrc} alt={item.name}
                  width={64} height={64}
                  style={{ borderRadius: 8, objectFit: 'cover', border: `1px solid ${itemBg}`, flexShrink: 0 }}
                />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <p style={{
                    fontSize: '0.85rem', fontWeight: 600,
                    margin: '0 0 2px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                    color: text
                  }}>
                    {item.name}
                  </p>
                  <p style={{ fontSize: '0.75rem', color: subtext, margin: '0 0 8px', textTransform: 'capitalize' }}>
                    {item.brand} · {item.product_category}
                  </p>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                      <button
                        onClick={() => updateQty(item.id, -1)}
                        style={{ width: 26, height: 26, borderRadius: 6, border: `1px solid ${btnBorder}`, background: btnBg, cursor: 'pointer', fontWeight: 700, fontSize: '1rem', lineHeight: 1, color: text }}
                      >−</button>
                      <span style={{ fontSize: '0.9rem', fontWeight: 600, minWidth: 22, textAlign: 'center', color: text }}>{item.quantity}</span>
                      <button
                        onClick={() => updateQty(item.id, 1)}
                        style={{ width: 26, height: 26, borderRadius: 6, border: `1px solid ${btnBorder}`, background: btnBg, cursor: 'pointer', fontWeight: 700, fontSize: '1rem', lineHeight: 1, color: text }}
                      >+</button>
                    </div>
                    <p style={{ fontSize: '0.9rem', fontWeight: 700, color: '#0076CE', margin: 0 }}>
                      €{(item.price * item.quantity).toFixed(2)}
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => remove(item.id)}
                  style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#ccc', fontSize: '1rem', padding: '0 0.25rem', flexShrink: 0, marginTop: 2 }}
                  onMouseEnter={e => (e.currentTarget.style.color = '#e53e3e')}
                  onMouseLeave={e => (e.currentTarget.style.color = '#ccc')}
                >
                  ✕
                </button>
              </div>
            ))
          )}
        </div>

        {/* Footer / checkout */}
        {cart.length > 0 && (
          <div style={{ padding: '1.25rem 1.5rem', borderTop: `1px solid ${border}`, background: surface }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
              <span style={{ fontSize: '0.95rem', fontWeight: 600, color: text }}>Total</span>
              <span style={{ fontSize: '1.2rem', fontWeight: 700, color: text }}>
                €{total.toFixed(2)}
              </span>
            </div>
            <button
              onClick={purchaseAll}
              disabled={loading}
              style={{
                width: '100%', padding: '0.9rem', borderRadius: 8, border: 'none',
                background: loading ? '#666' : (isDark ? '#0076CE' : '#1a1a1a'),
                color: '#fff',
                fontWeight: 700, fontSize: '0.95rem', cursor: loading ? 'not-allowed' : 'pointer',
                letterSpacing: '0.3px', transition: 'background 0.2s'
              }}
            >
              {loading ? 'Processing...' : `Purchase All (${totalQty} ${totalQty === 1 ? 'item' : 'items'}) — €${total.toFixed(2)}`}
            </button>
          </div>
        )}
      </div>
    </>
  )
}
