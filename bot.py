import os
import io
import sqlite3
import requests
import qrcode
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes
)
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
UPI_ID = os.getenv("UPI_ID", "growthindia299@oksbi")
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "-1003758981914"))
ADMIN_ID = int(os.getenv("ADMIN_ID", "8281475034"))

# ========== डेटाबेस ==========
conn = sqlite3.connect("users.db", check_same_thread=False)
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    first_name TEXT,
    username TEXT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()

# ========== प्लान डेटा ==========
# (लेबल, असली कीमत, पुरानी/MRP कीमत, छूट%)
UNIQUE_PLANS = [
    ("₹99", 79, 99, 20),
    ("₹79", 79, 99, 20),
    ("₹199", 179, 299, 40),
    ("₹299", 179, 299, 40),
    ("₹599", 300, 599, 50),
    ("₹150", 98, 150, 35),
    ("₹270", 149, 270, 45),
    ("₹320", 208, 320, 35),
]

# ========== QR जनरेटर ==========
def generate_qr(amount: int) -> io.BytesIO:
    upi_link = f"upi://pay?pa={UPI_ID}&pn=GrowthIndia&am={amount}&cu=INR"
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(upi_link)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

# ========== /start ==========
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    cur.execute(
        "INSERT OR REPLACE INTO users (user_id, first_name, username) VALUES (?, ?, ?)",
        (user.id, user.first_name, user.username or "")
    )
    conn.commit()

    img1_url = "https://raw.githubusercontent.com/growthindia299-cell/pom_bot/main/images/image1.jpg"
    img2_url = "https://raw.githubusercontent.com/growthindia299-cell/pom_bot/main/images/image2.jpeg"

    try:
        img1_resp = requests.get(img1_url, timeout=15)
        img1_resp.raise_for_status()
        await update.message.reply_photo(photo=img1_resp.content)

        img2_resp = requests.get(img2_url, timeout=15)
        img2_resp.raise_for_status()
        await update.message.reply_photo(photo=img2_resp.content)
    except Exception:
        await update.message.reply_text("⚠️ Image load nahi ho payi, thodi der baad try karein.")

    text = (
        f"🎬 *Top Indian Collection*\n"
        f"📦 *1 Lakh Pack Collection Upload*\n"
        f"🔥 *Go and Enjoy Watch Now*\n\n"
        f"👋 Hello *{user.first_name}*\n\n"
        f"👇 *Choose a Plan Below* 👇\n"
        f"💥 💥 💥"
    )

    # सभी 8 प्राइस बटन एक-एक करके अलग लाइन में
    keyboard = []
    for label, real, cross, disc in UNIQUE_PLANS:
        # बटन टेक्स्ट में स्ट्राइक नहीं दिखता, इसलिए साफ़ टेक्स्ट
        btn_text = f"₹{cross} → ₹{real}  ({disc}% OFF)"
        keyboard.append([InlineKeyboardButton(btn_text, callback_data=f"plan_{real}_{cross}_{disc}")])

    # नीचे वाले बटन
    keyboard.append([
        InlineKeyboardButton("📖 How to Buy", callback_data="howtobuy"),
        InlineKeyboardButton("🆘 Support", callback_data="support")
    ])
    keyboard.append([
        InlineKeyboardButton("📸 PROOF", callback_data="proof")
    ])

    await update.message.reply_text(
        text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown"
    )

# ========== बटन कॉलबैक ==========
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data.startswith("plan_"):
        parts = data.split("_")
        real_price = int(parts[1])
        cross_price = int(parts[2])
        discount = int(parts[3])
        save = cross_price - real_price

        # HTML से स्ट्राइक लाइन दिखाएँ
        text = (
            f"━━━━━━━━━━━━━━━\n"
            f"🔥 <b>{discount}% OFF</b>\n"
            f"🏷 MRP: <s>₹{cross_price}</s> → <b>₹{real_price}</b>\n"
            f"💸 You Save: ₹{save} ({discount}% OFF)\n"
            f"━━━━━━━━━━━━━━━\n\n"
            f"✨ <b>1 Lakh Pack Collection</b> ✨\n"
            f"━━━━━━━━━━━━━━━\n"
            f"📌 Full Collection Access\n"
            f"💰 Price: <s>₹{cross_price}</s> → <b>₹{real_price}</b> ({discount}% OFF)\n"
            f"━━━━━━━━━━━━━━━\n\n"
            f"⬇️ <b>Neeche tap karke pay karein aur turant apna ID paayein!</b>"
        )

        keyboard = [
            [InlineKeyboardButton("💳 Pay Now • Secure UPI", callback_data=f"pay_{real_price}_{cross_price}_{discount}")],
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_plans")]
        ]
        await query.edit_message_text(
            text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML"
        )

    elif data.startswith("pay_"):
        parts = data.split("_")
        real_price = int(parts[1])
        cross_price = int(parts[2])
        discount = int(parts[3])
        save = cross_price - real_price

        qr_buf = generate_qr(real_price)

        caption = (
            f"🔥 <b>{discount}% OFF</b>\n"
            f"🏷 MRP: <s>₹{cross_price}</s> → ₹{real_price}  (You Save ₹{save})\n"
            f"━━━━━━━━━━━━━━━\n"
            f"💳 <b>Scan & Pay Securely</b> ✨\n"
            f"━━━━━━━━━━━━━━━\n"
            f"💰 Amount: <b>₹{real_price}</b>\n"
            f"💳 UPI: <code>{UPI_ID}</code>\n"
            f"━━━━━━━━━━━━━━━\n\n"
            f"📱 Kisi bhi UPI app se ye QR scan karein\n"
            f"✔️ Amount ₹{real_price} automatically fill ho jayega\n"
            f"📱 Payment ke baad <b>Verify Payment</b> par tap karein aur screenshot bhejein"
        )

        keyboard = [
            [InlineKeyboardButton("✅ Verify Payment", callback_data=f"verify_{real_price}")],
            [InlineKeyboardButton("🔙 Back to Plan", callback_data="back_to_plans")]
        ]

        await query.message.delete()
        await query.message.chat.send_photo(
            photo=qr_buf,
            caption=caption,
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="HTML"
        )

    elif data.startswith("verify_"):
        amount = data.split("_")[1]
        context.user_data["pending_amount"] = amount
        context.user_data["awaiting_screenshot"] = True

        text = (
            f"📱 <b>Kripya apna payment screenshot ab bhejein</b>\n\n"
            f"Dhyan rakhein ki transaction ID saaf dikh rahi ho.\n\n"
            f"💰 Amount: ₹{amount}"
        )
        keyboard = [[InlineKeyboardButton("❌ Cancel", callback_data="cancel_verify")]]
        await query.edit_message_text(
            text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="HTML"
        )

    elif data == "back_to_plans":
        await query.message.delete()
        await start(update, context)

    elif data == "cancel_verify":
        context.user_data["awaiting_screenshot"] = False
        context.user_data["pending_amount"] = None
        await query.edit_message_text("❌ Verification cancelled. /start se dobara try karein.")

    elif data == "howtobuy":
        await query.answer("📖 Plan select karein, QR scan karein, phir Verify Payment par tap karein.", show_alert=True)

    elif data == "support":
        await query.answer("🆘 Support ke liye admin se contact karein.", show_alert=True)

    elif data == "proof":
        await query.answer("📸 Payment proof ke liye screenshot bhejein verification ke dauran.", show_alert=True)

# ========== स्क्रीनशॉट हैंडलर ==========
async def handle_screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("awaiting_screenshot"):
        return

    user = update.effective_user
    amount = context.user_data.get("pending_amount", "N/A")
    photo = update.message.photo[-1]

    caption = (
        f"🆕 <b>New Payment Verification Request</b>\n\n"
        f"👤 User: {user.first_name}\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"📛 Username: @{user.username or 'N/A'}\n"
        f"💰 Amount: ₹{amount}\n\n"
        f"⬇️ <b>Approve ya Reject karein</b>"
    )

    keyboard = [
        [
            InlineKeyboardButton("✅ Approve", callback_data=f"approve_{user.id}_{amount}"),
            InlineKeyboardButton("❌ Reject", callback_data=f"reject_{user.id}_{amount}")
        ]
    ]

    await context.bot.send_photo(
        chat_id=CHANNEL_ID,
        photo=photo.file_id,
        caption=caption,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="HTML"
    )

    await update.message.reply_text(
        "✅ Screenshot receive ho gaya! Admin verify karega, thoda intezaar karein."
    )
    context.user_data["awaiting_screenshot"] = False

# ========== एडमिन अप्रूव/रिजेक्ट ==========
async def admin_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.from_user.id != ADMIN_ID:
        await query.answer("⛔ Aap admin nahi hain!", show_alert=True)
        return

    data = query.data
    parts = data.split("_")
    action = parts[0]
    user_id = int(parts[1])
    amount = parts[2]

    if action == "approve":
        link = "https://t.me/your_channel_link"  # ⚠️ यहाँ अपना लिंक डालें
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=(
                    f"🎉 <b>Payment Approved!</b>\n\n"
                    f"💰 Amount: ₹{amount}\n"
                    f"🔗 <b>Aapka Link:</b> {link}\n\n"
                    f"Enjoy! 🎬"
                ),
                parse_mode="HTML"
            )
        except Exception:
            pass
        await query.edit_message_caption(
            caption=query.message.caption + "\n\n✅ <b>APPROVED</b>",
            parse_mode="HTML"
        )

    elif action == "reject":
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=(
                    f"❌ <b>Payment Rejected</b>\n\n"
                    f"💰 Amount: ₹{amount}\n"
                    f"Aapka payment verify nahi ho paya. Kripya sahi screenshot bhejein ya support se contact karein."
                ),
                parse_mode="HTML"
            )
        except Exception:
            pass
        await query.edit_message_caption(
            caption=query.message.caption + "\n\n❌ <b>REJECTED</b>",
            parse_mode="HTML"
        )

# ========== /users कमांड (सिर्फ एडमिन) ==========
async def users_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Ye command sirf admin ke liye hai.")
        return

    cur.execute("SELECT user_id, first_name, username, started_at FROM users ORDER BY started_at DESC")
    rows = cur.fetchall()

    if not rows:
        await update.message.reply_text("Abhi tak koi user ne start nahi kiya.")
        return

    text = f"📊 <b>Total Users: {len(rows)}</b>\n\n"
    for i, (uid, name, uname, ts) in enumerate(rows[:50], 1):
        text += f"{i}. {name} | @{uname or 'N/A'} | <code>{uid}</code>\n"

    if len(rows) > 50:
        text += f"\n... aur {len(rows)-50} users"

    await update.message.reply_text(text, parse_mode="HTML")

# ========== मेन ==========
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("users", users_command))
    app.add_handler(CallbackQueryHandler(button_callback, pattern="^(plan_|pay_|verify_|back_to_plans|cancel_verify|howtobuy|support|proof)"))
    app.add_handler(CallbackQueryHandler(admin_action, pattern="^(approve_|reject_)"))
    app.add_handler(MessageHandler(filters.PHOTO, handle_screenshot))

    print("Bot chal raha hai...")
    app.run_polling()

if __name__ == "__main__":
    main()
