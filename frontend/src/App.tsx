import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { BrowserRouter, Route, Routes, useNavigate, useParams } from 'react-router-dom'
import { Building2, CalendarDays, CheckCircle2, LoaderCircle, MapPin, Send, Users } from 'lucide-react'

interface Resource { id: number; name: string; category: string; description: string }
interface Room { id: number; name: string; description: string; location: string; capacity: number; price_per_hour: number; resources: Resource[] }
interface SuggestedRoom extends Omit<Room, 'resources'> { resources: string[]; match_category: string; score: number; explanation: string; missing_preferred: string[] }
interface ChatResponse {
  assistant_response: string
  structured_requirements: Record<string, unknown>
  clarification_required: boolean
  suggested_rooms: SuggestedRoom[]
  match_explanations: string[]
  booking_action_status: string
}
interface Booking { booking_reference: string; room_name: string; customer_name: string; customer_email: string; customer_phone: string; start_at: string; end_at: string; total_amount: number; status: string }

const API = '/api'

function Home() {
  const [sessionId] = useState(() => crypto.randomUUID())
  const [rooms, setRooms] = useState<Room[]>([])
  const [messages, setMessages] = useState<{ role: 'assistant' | 'user'; text: string; rooms?: SuggestedRoom[] }[]>([
    { role: 'assistant', text: 'Hi. Tell me what room you need, including the date, time, duration, and number of people.' },
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [mobileTab, setMobileTab] = useState<'chat' | 'catalogue'>('chat')
  const [selectedRoom, setSelectedRoom] = useState<number | null>(null)
  const [contactOpen, setContactOpen] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    fetch(`${API}/rooms`).then(r => r.json()).then(setRooms).catch(() => setRooms([]))
  }, [])

  const sendMessage = async (event?: FormEvent) => {
    event?.preventDefault()
    const text = input.trim()
    if (!text || loading) return
    setMessages(prev => [...prev, { role: 'user', text }])
    setInput('')
    setLoading(true)
    try {
      const response = await fetch(`${API}/chat`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ session_id: sessionId, message: text }) })
      const data: ChatResponse = await response.json()
      setMessages(prev => [...prev, { role: 'assistant', text: data.assistant_response, rooms: data.suggested_rooms }])
      if (data.booking_action_status === 'awaiting_contact_details') setContactOpen(true)
    } catch {
      setMessages(prev => [...prev, { role: 'assistant', text: 'The booking assistant is temporarily unavailable. Please try again.' }])
    } finally {
      setLoading(false)
    }
  }

  const prepareBooking = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!selectedRoom) return
    const form = new FormData(event.currentTarget)
    setLoading(true)
    try {
      const response = await fetch(`${API}/bookings`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, room_id: selectedRoom, customer_name: form.get('name'), customer_email: form.get('email'), customer_phone: form.get('phone'), confirmed: form.get('confirmed') === 'on' }),
      })
      if (!response.ok) throw new Error((await response.json()).detail || 'Could not prepare booking')
      const booking: Booking = await response.json()
      navigate(`/checkout/${booking.booking_reference}`)
    } catch (error) {
      setMessages(prev => [...prev, { role: 'assistant', text: error instanceof Error ? error.message : 'Could not prepare booking.' }])
    } finally {
      setLoading(false)
    }
  }

  const selectRoom = async (room: SuggestedRoom) => {
    setSelectedRoom(room.id)
    setInput('')
    setMessages(prev => [...prev, { role: 'user', text: `I'll take ${room.name}` }])
    setLoading(true)
    try {
      const response = await fetch(`${API}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, message: `I'll take ${room.name}` }),
      })
      const data: ChatResponse = await response.json()
      setMessages(prev => [...prev, { role: 'assistant', text: data.assistant_response, rooms: data.suggested_rooms }])
      if (data.booking_action_status === 'awaiting_contact_details') setContactOpen(true)
    } catch {
      setMessages(prev => [...prev, { role: 'assistant', text: 'The booking assistant is temporarily unavailable. Please try again.' }])
    } finally {
      setLoading(false)
    }
  }

  return <main className="app-shell">
    <header className="topbar"><div className="brand-mark"><Building2 size={20}/></div><div><strong>Workspace</strong><span>Resource booking</span></div></header>
    <div className="mobile-tabs"><button className={mobileTab === 'chat' ? 'active' : ''} onClick={() => setMobileTab('chat')}>Booking assistant</button><button className={mobileTab === 'catalogue' ? 'active' : ''} onClick={() => setMobileTab('catalogue')}>Room catalogue</button></div>
    <div className="workspace">
      <section className={`chat-panel ${mobileTab === 'chat' ? 'mobile-active' : ''}`}>
        <div className="chat-heading"><div><span className="status-dot"/>Booking assistant</div><small>Local AI</small></div>
        <div className="messages">
          {messages.map((message, index) => <div key={index} className={`message-row ${message.role}`}>
            {message.role === 'assistant' && <div className="assistant-avatar"><Building2 size={16}/></div>}
            <div className="message-content"><p>{message.text}</p>{message.rooms?.map(room => <article className="room-card" key={room.id}>
              <div className="room-card-head"><div><span className="match-tag">{room.match_category}</span><h3>{room.name}</h3></div><strong>₹{room.price_per_hour}/hr</strong></div>
              <div className="room-meta"><span><Users size={14}/> Up to {room.capacity}</span><span><MapPin size={14}/> {room.location}</span></div>
              <p>{room.explanation}</p><div className="resource-list">{room.resources.slice(0, 5).map(resource => <span key={resource}>{resource}</span>)}</div>
              <button className="select-button" onClick={() => selectRoom(room)}>Select room</button>
            </article>)}</div>
          </div>)}
          {loading && <div className="message-row assistant"><div className="assistant-avatar"><LoaderCircle className="spin" size={16}/></div><div className="typing">Checking options...</div></div>}
        </div>
        {contactOpen && <form className="contact-form" onSubmit={prepareBooking}><h3>Booking details</h3><div className="contact-grid"><input name="name" required minLength={2} placeholder="Full name"/><input name="email" required type="email" placeholder="Email address"/><input name="phone" required placeholder="Mobile number"/></div><label className="confirm-check"><input name="confirmed" type="checkbox" required/> I confirm these booking details</label><button type="submit" disabled={loading}>Prepare booking</button></form>}
        <form className="composer" onSubmit={sendMessage}><input value={input} onChange={event => setInput(event.target.value)} placeholder="Describe the room you need..."/><button aria-label="Send message" disabled={loading || !input.trim()}><Send size={18}/></button></form>
      </section>
      <aside className={`catalogue ${mobileTab === 'catalogue' ? 'mobile-active' : ''}`}><div className="catalogue-heading"><div><h2>Room catalogue</h2><p>{rooms.length} available spaces</p></div><CalendarDays size={20}/></div><div className="room-list">{rooms.map(room => <article className="catalogue-card" key={room.id}><div className="catalogue-card-head"><h3>{room.name}</h3><strong>₹{room.price_per_hour}/hr</strong></div><p>{room.description}</p><div className="room-meta"><span><Users size={14}/> {room.capacity} people</span><span><MapPin size={14}/> {room.location}</span></div><div className="resource-list">{room.resources.slice(0, 4).map(resource => <span key={resource.id}>{resource.name}</span>)}</div></article>)}</div></aside>
    </div>
  </main>
}

function Checkout() {
  const { reference } = useParams()
  const [booking, setBooking] = useState<Booking | null>(null)
  const [error, setError] = useState('')
  const [processing, setProcessing] = useState(false)
  useEffect(() => { fetch(`${API}/bookings/${reference}`).then(async r => { if (!r.ok) throw new Error('Booking not found'); return r.json() }).then(setBooking).catch(e => setError(e.message)) }, [reference])
  const pay = async () => { setProcessing(true); const r = await fetch(`${API}/bookings/${reference}/demo-payment`, { method: 'POST' }); if (r.ok) setBooking(await r.json()); else setError((await r.json()).detail); setProcessing(false) }
  const dateLabel = useMemo(() => booking ? new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(booking.start_at)) : '', [booking])
  if (error) return <main className="checkout-page"><div className="checkout-box"><h2>Unable to open checkout</h2><p>{error}</p></div></main>
  if (!booking) return <main className="checkout-page"><LoaderCircle className="spin"/></main>
  return <main className="checkout-page"><div className="checkout-box"><div className="checkout-head"><div className="brand-mark"><Building2 size={20}/></div><div><span>Booking verification</span><strong>{booking.booking_reference}</strong></div></div>{booking.status === 'confirmed' && <div className="confirmed-banner"><CheckCircle2 size={20}/><div><strong>Booking confirmed</strong><span>Demo payment completed successfully</span></div></div>}<section className="summary-section"><h2>{booking.room_name}</h2><div className="summary-row"><span>Date and time</span><strong>{dateLabel}</strong></div><div className="summary-row"><span>Guest</span><strong>{booking.customer_name}</strong></div><div className="summary-row"><span>Contact</span><strong>{booking.customer_email}<br/>{booking.customer_phone}</strong></div><div className="summary-row total"><span>Total amount</span><strong>₹{booking.total_amount}</strong></div></section><div className="payment-note"><strong>Status: {booking.status}</strong><span>This is a demonstration. No real money is collected.</span></div>{booking.status !== 'confirmed' && <button className="demo-pay" onClick={pay} disabled={processing}>{processing ? 'Processing...' : 'Complete demo payment'}</button>}</div></main>
}

export default function App() { return <BrowserRouter><Routes><Route path="/" element={<Home/>}/><Route path="/checkout/:reference" element={<Checkout/>}/></Routes></BrowserRouter> }
