import logging
import re

import httpx
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters

from app.core.config import settings

logger = logging.getLogger("app.telegram")
API_BASE_URL = "http://127.0.0.1:8000/api"
conversations: dict[int, dict] = {}


def session_id(chat_id: int) -> str:
    return f"telegram:{chat_id}"


async def api_post(path: str, payload: dict) -> httpx.Response:
    async with httpx.AsyncClient(timeout=30) as client:
        return await client.post(f"{API_BASE_URL}{path}", json=payload)


def format_recommendation_summary(data: dict) -> str:
    primary = data.get("primary_recommendation")
    alternatives = data.get("alternatives") or []
    requirements = data.get("structured_requirements") or {}
    if not primary:
        return "No validated primary recommendation is available yet. Please answer the missing booking details."

    duration = float(requirements.get("duration_minutes") or 60) / 60
    primary_total = float(primary.get("estimated_total_cost") or primary["price_per_hour"] * duration)
    lines = [
        "I’ve evaluated the available rooms.",
        "",
        "Primary recommendation:",
        f"• {primary['name']} - ₹{primary_total:,.2f} total",
        f"• Capacity: {primary['capacity']} people",
        f"• Location: {primary['location']}",
        f"• Facilities: {', '.join(primary.get('resources', []))}",
        f"• Availability: Full {duration:g}-hour interval",
        "",
    ]
    if alternatives:
        lines.append("Useful alternatives:")
        for room in alternatives:
            total = float(room.get("estimated_total_cost") or room["price_per_hour"] * duration)
            lines.append(f"• {room['name']} - ₹{total:,.2f} total; {room['capacity']} people; {room['location']}")
        lines.append("")
    lines.append("Choose the primary recommendation or one of the alternatives.")
    return "\n".join(lines)


async def send_recommendations(update: Update, chat_id: int, data: dict):
    rooms = data.get("suggested_rooms", [])
    primary = data.get("primary_recommendation") or (rooms[0] if rooms else None)
    alternatives = data.get("alternatives") or rooms[1:3]
    if data.get("booking_action_status") in ("needs_clarification", "invalid_time"):
        await update.effective_message.reply_text(data.get("assistant_response", "Please provide the missing booking details."))
        return
    if not primary:
        await update.effective_message.reply_text(data.get("assistant_response", "No suitable room has been validated yet. Please continue with the missing booking details."))
        return
    if data.get("booking_action_status") == "no_matches":
        await update.effective_message.reply_text(data.get("assistant_response", "No suitable room was found."))
        return

    signature = (
        primary and primary.get("id"),
        tuple(room.get("id") for room in alternatives),
        tuple((key, str(value)) for key, value in sorted((data.get("structured_requirements") or {}).items())),
    )
    previous_signature = conversations.get(chat_id, {}).get("recommendation_signature")
    conversations[chat_id] = {
        **conversations.get(chat_id, {}),
        "rooms": rooms,
        "primary_room": primary,
        "alternatives": alternatives,
        "structured_requirements": data.get("structured_requirements", {}),
        "recommendation_signature": signature,
    }
    keyboard = []
    if primary:
        duration = float((data.get("structured_requirements") or {}).get("duration_minutes") or 60) / 60
        primary_total = float(primary.get("estimated_total_cost") or primary["price_per_hour"] * duration)
        keyboard.append([InlineKeyboardButton(
            f"Approve: {primary['name']} - ₹{primary_total:,.2f}",
            callback_data=f"approve_room:{primary['id']}",
        )])
    for room in alternatives:
        keyboard.append([InlineKeyboardButton(
            f"Alternative: {room['name']}",
            callback_data=f"select_room:{room['id']}",
        )])
    reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
    if previous_signature == signature:
        await update.effective_message.reply_text("Please use the approval or alternative buttons shown above.", reply_markup=reply_markup)
        return
    await update.effective_message.reply_text(format_recommendation_summary(data), reply_markup=reply_markup)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    conversations[chat_id] = {"phase": "chat", "rooms": [], "contact": {}}
    await update.effective_message.reply_text(
        "Hi. Describe the room you need, including date, time, duration, and number of people."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "Send a natural-language room request, answer clarification questions, select a room, "
        "provide name/email/mobile details, and confirm. Use /cancel to reset."
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    await api_post("/chat", {"session_id": session_id(chat_id), "message": "/cancel"})
    conversations[chat_id] = {"phase": "chat", "rooms": [], "contact": {}}
    await update.effective_message.reply_text("Booking conversation cancelled.")


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id
    if not query.data:
        return
    if query.data.startswith("approve_room:"):
        query.data = query.data.replace("approve_room:", "select_room:", 1)
    elif not query.data.startswith("select_room:"):
        return
    room_id = int(query.data.split(":", 1)[1])
    state = conversations.setdefault(chat_id, {"phase": "chat", "rooms": [], "contact": {}})
    selected = next((room for room in state.get("rooms", []) if room["id"] == room_id), None)
    if not selected:
        await query.edit_message_text("That room is no longer available in this conversation. Please search again.")
        return

    state["selected_room_id"] = room_id
    state["selected_room"] = selected
    state["phase"] = "collect_name"
    state["contact"] = {}
    response = await api_post("/chat", {
        "session_id": session_id(chat_id),
        "message": f"I'll take {selected['name']}",
    })
    if response.status_code == 200:
        await query.edit_message_text(f"You selected {selected['name']}. What is your full name?")
    else:
        await query.edit_message_text("Could not select that room. Please try again.")


async def message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    text = (update.effective_message.text or "").strip()
    state = conversations.setdefault(chat_id, {"phase": "chat", "rooms": [], "contact": {}})

    if state["phase"] == "chat" and state.get("primary_room"):
        approval_text = text.lower()
        primary = state["primary_room"]
        should_select_primary = approval_text in ("yes", "approve", "confirm", "book it", "primary", "approve primary")
        should_select_primary = should_select_primary or primary["name"].lower() in approval_text
        if should_select_primary:
            state["selected_room_id"] = primary["id"]
            state["selected_room"] = primary
            state["phase"] = "collect_name"
            state["contact"] = {}
            response = await api_post("/chat", {"session_id": session_id(chat_id), "message": f"I'll take {primary['name']}"})
            if response.status_code == 200:
                await update.effective_message.reply_text(f"Selected {primary['name']}. What is your full name?")
            else:
                await update.effective_message.reply_text("Could not select that room. Please try again.")
            return

        for room in state.get("alternatives", []):
            if room["name"].lower() in approval_text:
                state["selected_room_id"] = room["id"]
                state["selected_room"] = room
                state["phase"] = "collect_name"
                state["contact"] = {}
                await api_post("/chat", {"session_id": session_id(chat_id), "message": f"I'll take {room['name']}"})
                await update.effective_message.reply_text(f"Selected {room['name']}. What is your full name?")
                return

    if state["phase"] == "collect_name":
        state["contact"]["name"] = text
        state["phase"] = "collect_email"
        await update.effective_message.reply_text("What email address should be used for the booking?")
        return
    if state["phase"] == "collect_email":
        if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", text):
            await update.effective_message.reply_text("Please enter a valid email address.")
            return
        state["contact"]["email"] = text
        state["phase"] = "collect_phone"
        await update.effective_message.reply_text("What mobile number should be used for the booking?")
        return
    if state["phase"] == "collect_phone":
        if not re.match(r"^[+]?[0-9 ()-]{7,30}$", text):
            await update.effective_message.reply_text("Please enter a valid mobile number.")
            return
        state["contact"]["phone"] = text
        state["phase"] = "confirm"
        keyboard = [[InlineKeyboardButton("Approve booking and proceed to checkout", callback_data="confirm_booking")]]
        contact = state["contact"]
        room = state.get("selected_room", {})
        requirements = state.get("structured_requirements", {})
        duration = requirements.get("duration_minutes", 60)
        estimated = float(room.get("estimated_total_cost") or room.get("price_per_hour", 0) * (float(duration) / 60))
        await update.effective_message.reply_text(
            f"Verify booking summary:\n"
            f"Room: {room.get('name', 'Selected room')}\n"
            f"Date: {requirements.get('date', '')}\nTime: {requirements.get('start_time', '')}\n"
            f"Duration: {float(duration) / 60:g} hour(s)\nAttendees: {requirements.get('attendees', '')}\n"
            f"Resources: {', '.join(room.get('resources', []))}\n"
            f"Estimated total: Rs {estimated:.2f}\n"
            f"Customer: {contact['name']}\nEmail: {contact['email']}\nMobile: {contact['phone']}",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return

    response = await api_post("/chat", {"session_id": session_id(chat_id), "message": text})
    if response.status_code != 200:
        await update.effective_message.reply_text("The booking assistant is temporarily unavailable. Please try again.")
        return
    data = response.json()
    await send_recommendations(update, chat_id, data)


async def confirm_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = update.effective_chat.id
    state = conversations.get(chat_id, {})
    if state.get("phase") != "confirm" or not state.get("selected_room_id"):
        await query.edit_message_text("Please select a room before confirming.")
        return
    contact = state.get("contact", {})
    response = await api_post("/bookings", {
        "session_id": session_id(chat_id),
        "room_id": state["selected_room_id"],
        "customer_name": contact.get("name"),
        "customer_email": contact.get("email"),
        "customer_phone": contact.get("phone"),
        "confirmed": True,
        "approved_summary": True,
    })
    if response.status_code != 200:
        await query.edit_message_text(response.json().get("detail", "Could not prepare the booking."))
        return
    booking = response.json()
    checkout_url = f"{settings.frontend_base_url}/checkout/{booking['booking_reference']}"
    keyboard = [[InlineKeyboardButton("Open demo checkout", url=checkout_url)]]
    await query.edit_message_text(
        f"Booking prepared: {booking['booking_reference']}\nStatus: pending_payment",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


def build_application():
    application = Application.builder().token(settings.telegram_bot_token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("cancel", cancel))
    application.add_handler(CallbackQueryHandler(confirm_callback, pattern=r"^confirm_booking$"))
    application.add_handler(CallbackQueryHandler(callback, pattern=r"^(select_room|approve_room):"))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message))
    return application


def main():
    if not settings.telegram_enabled:
        print("Telegram bot is disabled. Set TELEGRAM_ENABLED=true and TELEGRAM_BOT_TOKEN in backend/.env.")
        return
    if not settings.telegram_bot_token:
        print("Telegram bot token is missing. Set TELEGRAM_BOT_TOKEN in backend/.env.")
        return
    logging.basicConfig(level=logging.INFO)
    application = build_application()
    application.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
