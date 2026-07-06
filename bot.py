import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
    CallbackQueryHandler,
)

# ====== CONFIG - set these as Environment Variables on Render (not here) ======
BOT_TOKEN = os.environ["8675460036:AAHORCGRyp36cssoeCB53Gzvc9Dt_ug5o6g"]
CHANNEL_USERNAME = os.environ["ANDRO_M1"]      # e.g. @yourchannel or -100123456789
ADMIN_ID = int(os.environ["1841945781"])
WEBHOOK_URL = os.environ["WEBHOOK_URL"]                 # e.g. https://your-app.onrender.com
PORT = int(os.environ.get("PORT", 10000))
# ==================================

logging.basicConfig(level=logging.INFO)

message_map = {}


async def is_member(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    try:
        channel = CHANNEL_USERNAME
        if channel.lstrip("-").isdigit():
            channel = int(channel)
        member = await context.bot.get_chat_member(channel, user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception as e:
        logging.error(f"Membership check failed: {e}")
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if await is_member(user.id, context):
        await update.message.reply_text(
            "You're all set! Send me any message and it will be forwarded privately."
        )
    else:
        display = CHANNEL_USERNAME.lstrip('@') if CHANNEL_USERNAME.startswith('@') else CHANNEL_USERNAME
        keyboard = [
            [InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{display}")],
            [InlineKeyboardButton("✅ I've Joined", callback_data="check_membership")],
        ]
        await update.message.reply_text(
            "Please join our channel first to use this bot:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


async def check_membership_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = query.from_user
    await query.answer()

    if await is_member(user.id, context):
        await query.edit_message_text("You're verified! Send me any message and it will be forwarded privately.")
    else:
        await query.answer("You haven't joined the channel yet!", show_alert=True)


async def relay_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if not await is_member(user.id, context):
        display = CHANNEL_USERNAME.lstrip('@') if CHANNEL_USERNAME.startswith('@') else CHANNEL_USERNAME
        keyboard = [
            [InlineKeyboardButton("📢 Join Channel", url=f"https://t.me/{display}")],
            [InlineKeyboardButton("✅ I've Joined", callback_data="check_membership")],
        ]
        await update.message.reply_text(
            "You need to join our channel before sending messages:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return

    sender_info = f"👤 From: {user.full_name}"
    if user.username:
        sender_info += f" (@{user.username})"
    sender_info += f"\n🆔 ID: {user.id}"

    await context.bot.send_message(chat_id=ADMIN_ID, text=sender_info)
    forwarded = await update.message.forward(chat_id=ADMIN_ID)
    message_map[forwarded.message_id] = user.id

    await update.message.reply_text("✅ Your message has been sent.")


async def admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not update.message.reply_to_message:
        return

    replied_id = update.message.reply_to_message.message_id
    target_user_id = message_map.get(replied_id)

    if target_user_id:
        try:
            await context.bot.send_message(chat_id=target_user_id, text=update.message.text)
            await update.message.reply_text("✅ Reply sent.")
        except Exception as e:
            await update.message.reply_text(f"❌ Failed to send reply: {e}")
    else:
        await update.message.reply_text("⚠️ Couldn't find who this message belongs to (bot may have restarted).")


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(
        MessageHandler(filters.TEXT & filters.User(user_id=ADMIN_ID) & filters.REPLY, admin_reply)
    )
    app.add_handler(
        MessageHandler(
            (filters.TEXT | filters.PHOTO | filters.Document.ALL | filters.VIDEO | filters.VOICE)
            & ~filters.User(user_id=ADMIN_ID),
            relay_message,
        )
    )
    app.add_handler(CallbackQueryHandler(check_membership_callback, pattern="check_membership"))

    print(f"Starting webhook on port {PORT}...")
    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=BOT_TOKEN,
        webhook_url=f"{WEBHOOK_URL}/{BOT_TOKEN}",
    )


if __name__ == "__main__":
    main()
