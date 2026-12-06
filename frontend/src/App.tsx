import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { BrowserRouter, Route, Routes, useNavigate, useParams } from 'react-router-dom'
import { Building2, CalendarDays, CheckCircle2, LoaderCircle, MapPin, Send, Users, X } from 'lucide-react'
import AssistantMessage from './components/AssistantMessage'

interface Resource { id: number; name: string; category: string; description: string }
interface Room { id: number; name: string; description: string; location: string; capacity: number; price_per_hour: number; resources: Resource[] }
interface SuggestedRoom extends Omit<Room, 'resources'> { resources: string[]; match_category: string; score: number; explanation: string; missing_preferred: string[]; estimated_total_cost?: number; availability_status?: string }
interface ChatResponse {
  assistant_response: string
  structured_requirements: Record<string, unknown>
  clarification_required: boolean
  suggested_rooms: SuggestedRoom[]
  match_explanations: string[]
  booking_action_status: string
  primary_recommendation?: SuggestedRoom | null
  alternatives?: SuggestedRoom[]
  decision_summary?: string
  workflow_state?: string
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
  const [bookingRoom, setBookingRoom] = useState<Room | null>(null)
  const [detailRoom, setDetailRoom] = useState<Room | null>(null)
  const [directDuration, setDirectDuration] = useState(60)
  const [selectedRecommendation, setSelectedRecommendation] = useState<SuggestedRoom | null>(null)
  const [structuredRequirements, setStructuredRequirements] = useState<Record<string, unknown>>({})
  const [showAlternatives, setShowAlternatives] = useState(false)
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
      if (!response.ok) {
        const error = await response.json()
        throw new Error(error.detail || 'Could not process your request')
      }
      const data: ChatResponse = await response.json()
      setStructuredRequirements(data.structured_requirements)
      setSelectedRecommendation(data.primary_recommendation || null)
      setShowAlternatives(false)
      setMessages(prev => [...prev, { role: 'assistant', text: data.assistant_response, rooms: data.suggested_rooms }])
      if (data.booking_action_status === 'awaiting_contact_details') setContactOpen(true)
    } catch (error) {
      setMessages(prev => [...prev, { role: 'assistant', text: error instanceof Error ? error.message : 'The booking assistant is temporarily unavailable.' }])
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
        body: JSON.stringify({ session_id: sessionId, room_id: selectedRoom, customer_name: form.get('name'), customer_email: form.get('email'), customer_phone: form.get('phone'), confirmed: true, approved_summary: true }),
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

  const submitDirectBooking = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!bookingRoom) return
    const form = new FormData(event.currentTarget)
    setLoading(true)
    try {
      const duration = Number(form.get('duration'))
      const response = await fetch(`${API}/bookings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          room_id: bookingRoom.id,
          customer_name: form.get('name'),
          customer_email: form.get('email'),
          customer_phone: form.get('phone'),
          confirmed: form.get('confirmed') === 'on',
          booking_date: form.get('date'),
          start_time: form.get('start'),
          duration_minutes: duration,
          attendees: Number(form.get('attendees')),
          purpose: form.get('purpose'),
        }),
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

  const directEstimatedAmount = (room: Room | null, duration: number) => room ? room.price_per_hour * duration / 60 : 0

  const selectRoom = async (room: SuggestedRoom) => {
    setSelectedRoom(room.id)
    setSelectedRecommendation(room)
    setInput('')
    setMessages(prev => [...prev, { role: 'user', text: `I'll take ${room.name}` }])
    setLoading(true)
    try {
      const response = await fetch(`${API}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, message: `I'll take ${room.name}` }),
      })
      if (!response.ok) {
        const error = await response.json()
        throw new Error(error.detail || 'Could not process room selection')
      }
      const data: ChatResponse = await response.json()
      setStructuredRequirements(data.structured_requirements)
      setSelectedRecommendation(data.primary_recommendation || room)
      setMessages(prev => [...prev, { role: 'assistant', text: data.assistant_response, rooms: data.suggested_rooms }])
      if (data.booking_action_status === 'awaiting_contact_details') setContactOpen(true)
    } catch (error) {
      setMessages(prev => [...prev, { role: 'assistant', text: error instanceof Error ? error.message : 'The booking assistant is temporarily unavailable.' }])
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
            <div className="message-content"><AssistantMessage text={message.text}/>{message.rooms?.filter((_, roomIndex) => roomIndex === 0 || showAlternatives).map((room, roomIndex) => <article className={`room-card ${roomIndex === 0 ? 'primary-room-card' : 'alternative-room-card'}`} key={room.id}>
              <div className="room-card-head"><div>{roomIndex === 0 ? <span className="primary-badge">Primary recommendation</span> : <span className="match-tag">Alternative</span>}<h3>{room.name}</h3></div><div className="room-price"><strong>₹{room.price_per_hour}/hr</strong>{room.estimated_total_cost != null && <small>₹{room.estimated_total_cost} estimated</small>}</div></div>
              <div className="room-meta"><span><Users size={14}/> Up to {room.capacity}</span><span><MapPin size={14}/> {room.location}</span></div>
              <p>{room.explanation}</p><div className="availability-line">{room.availability_status === 'available' ? 'Available for the requested interval' : 'Availability requires review'}</div><div className="resource-list">{room.resources.slice(0, 5).map(resource => <span key={resource}>{resource}</span>)}</div>
              {roomIndex === 0 && <button type="button" className="view-alternatives-button" onClick={() => setShowAlternatives(value => !value)}>{showAlternatives ? 'Hide alternatives' : 'View alternatives'}</button>}<button className="select-button" onClick={() => selectRoom(room)}>{roomIndex === 0 ? 'Approve recommended room' : 'Choose this alternative'}</button>
            </article>)}</div>
          </div>)}
          {loading && <div className="message-row assistant"><div className="assistant-avatar"><LoaderCircle className="spin" size={16}/></div><div className="typing">Checking options...</div></div>}
        </div>
        {contactOpen && <form className="contact-form approval-summary" onSubmit={prepareBooking}><h3>Verify booking details</h3>{selectedRecommendation && <div className="approval-room"><strong>{selectedRecommendation.name}</strong><span>{selectedRecommendation.location} · ₹{selectedRecommendation.price_per_hour}/hour</span><span>{selectedRecommendation.resources.join(', ')}</span></div>}<div className="approval-grid"><span><b>Date</b>{String(structuredRequirements.date || '')}</span><span><b>Time</b>{String(structuredRequirements.start_time || '')}</span><span><b>Duration</b>{Number(structuredRequirements.duration_minutes || 0) / 60} hour(s)</span><span><b>Attendees</b>{String(structuredRequirements.attendees || '')}</span><span><b>Purpose</b>{String(structuredRequirements.purpose || 'Team meeting')}</span><span><b>Estimated total</b>₹{selectedRecommendation?.estimated_total_cost || (selectedRecommendation ? selectedRecommendation.price_per_hour * (Number(structuredRequirements.duration_minutes || 60) / 60) : 0)}</span></div><div className="contact-grid"><input name="name" required minLength={2} placeholder="Full name"/><input name="email" required type="email" placeholder="Email address"/><input name="phone" required placeholder="Mobile number"/></div><button type="submit" disabled={loading}>Approve booking and proceed to checkout</button></form>}
        <form className="composer" onSubmit={sendMessage}><input value={input} onChange={event => setInput(event.target.value)} placeholder="Describe the room you need..."/><button aria-label="Send message" disabled={loading || !input.trim()}><Send size={18}/></button></form>
      </section>
      <aside className={`catalogue ${mobileTab === 'catalogue' ? 'mobile-active' : ''}`}><div className="catalogue-heading"><div><div className="catalogue-title"><h2>Room catalogue</h2><span className="mock-badge">Mock Data</span></div><p>{rooms.length} available spaces</p></div><CalendarDays size={20}/></div><div className="room-list">{rooms.map(room => <article className="catalogue-card" key={room.id}><div className="catalogue-card-head"><h3>{room.name}</h3><strong>₹{room.price_per_hour}/hr</strong></div><p>{room.description}</p><div className="room-meta"><span><Users size={14}/> {room.capacity} people</span><span><MapPin size={14}/> {room.location}</span></div><div className="resource-list">{room.resources.slice(0, 4).map(resource => <span key={resource.id}>{resource.name}</span>)}</div><div className="catalogue-actions"><button type="button" onClick={() => setDetailRoom(room)}>View Details</button><button type="button" onClick={() => setBookingRoom(room)}>Book This Room</button></div></article>)}</div></aside>
    </div>
    {detailRoom && <div className="modal-backdrop" role="presentation" onMouseDown={() => setDetailRoom(null)}><section className="room-modal" role="dialog" aria-modal="true" aria-label="Room details" onMouseDown={event => event.stopPropagation()}><button className="modal-close" type="button" aria-label="Close" onClick={() => setDetailRoom(null)}><X size={18}/></button><h2>{detailRoom.name}</h2><p>{detailRoom.description}</p><div className="room-meta"><span><Users size={14}/> Up to {detailRoom.capacity} people</span><span><MapPin size={14}/> {detailRoom.location}</span></div><strong className="modal-price">₹{detailRoom.price_per_hour}/hour</strong><div className="resource-list modal-resources">{detailRoom.resources.map(resource => <span key={resource.id}>{resource.name}</span>)}</div><button className="modal-primary" type="button" onClick={() => { setBookingRoom(detailRoom); setDetailRoom(null) }}>Book This Room</button></section></div>}
    {bookingRoom && <div className="modal-backdrop" role="presentation" onMouseDown={() => setBookingRoom(null)}><section className="room-modal booking-modal" role="dialog" aria-modal="true" aria-label="Book room" onMouseDown={event => event.stopPropagation()}><button className="modal-close" type="button" aria-label="Close" onClick={() => setBookingRoom(null)}><X size={18}/></button><h2>Book {bookingRoom.name}</h2><p>{bookingRoom.location} · Up to {bookingRoom.capacity} people</p><form className="direct-form" onSubmit={submitDirectBooking}><div className="direct-grid"><label>Booking date<input name="date" type="date" required/></label><label>Start time<input name="start" type="time" required/></label><label>Duration<select name="duration" defaultValue="60" onChange={event => setDirectDuration(Number(event.target.value))}><option value="60">1 hour</option><option value="120">2 hours</option><option value="180">3 hours</option><option value="240">4 hours</option></select></label><label>Attendees<input name="attendees" type="number" min="1" max={bookingRoom.capacity} required/></label></div><label>Purpose of booking<input name="purpose" required placeholder="Team meeting"/></label><div className="direct-grid"><input name="name" required minLength={2} placeholder="Full name"/><input name="email" required type="email" placeholder="Email address"/><input name="phone" required placeholder="Mobile number"/></div><label className="confirm-check"><input name="confirmed" type="checkbox" required/> I confirm these booking details</label><div className="booking-review"><span>Estimated total</span><strong>₹<span id="direct-total">{directEstimatedAmount(bookingRoom, directDuration)}</span></strong></div><button className="modal-primary" type="submit" disabled={loading}>Prepare booking</button></form></section></div>}
    <footer className="demo-footer">Demo Environment: All rooms, resources, facilities, prices, and availability displayed are mock data generated for demonstration purposes only. No real venue inventory or live payment processing is connected.</footer>
  </main>
}

function Checkout() {
  const { reference } = useParams()
  const [booking, setBooking] = useState<Booking | null>(null)
  const [error, setError] = useState('')
  const [processing, setProcessing] = useState(false)
  useEffect(() => { fetch(`${API}/bookings/${reference}`).then(async r => { if (!r.ok) throw new Error('Booking not found'); return r.json() }).then(setBooking).catch(e => setError(e.message)) }, [reference])
  const pay = async () => { setProcessing(true); const r = await fetch(`${API}/bookings/${reference}/demo-payment`, { method: 'POST' }); if (r.ok) setBooking(await r.json()); else setError((await r.json()).detail || 'Demo payment could not be completed'); setProcessing(false) }
  const dateLabel = useMemo(() => booking ? new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(booking.start_at)) : '', [booking])
  if (error) return <main className="checkout-page"><div className="checkout-box"><h2>Unable to open checkout</h2><p>{error}</p></div></main>
  if (!booking) return <main className="checkout-page"><LoaderCircle className="spin"/></main>
  return <main className="checkout-page"><div className="checkout-box"><div className="checkout-head"><div className="brand-mark"><Building2 size={20}/></div><div><span>Booking verification</span><strong>{booking.booking_reference}</strong></div></div>{booking.status === 'confirmed' && <div className="confirmed-banner"><CheckCircle2 size={20}/><div><strong>Booking confirmed</strong><span>Demo payment completed successfully</span></div></div>}<section className="summary-section"><h2>{booking.room_name}</h2><div className="summary-row"><span>Date and time</span><strong>{dateLabel}</strong></div><div className="summary-row"><span>Guest</span><strong>{booking.customer_name}</strong></div><div className="summary-row"><span>Contact</span><strong>{booking.customer_email}<br/>{booking.customer_phone}</strong></div><div className="summary-row total"><span>Total amount</span><strong>₹{booking.total_amount}</strong></div></section><div className="payment-note"><strong>Status: {booking.status}</strong><span>This is a demonstration. No real money is collected.</span></div>{booking.status !== 'confirmed' && <button className="demo-pay" onClick={pay} disabled={processing}>{processing ? 'Processing...' : 'Complete demo payment'}</button>}</div></main>
}

export default function App() { return <BrowserRouter><Routes><Route path="/" element={<Home/>}/><Route path="/checkout/:reference" element={<Checkout/>}/></Routes></BrowserRouter> }
