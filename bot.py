import os
import io
import sqlite3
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
# (बटन टेक्स्ट, असली कीमत, क्रॉस कीमत, छूट%)
PLANS = [
    ("₹99", 79, 99, 20),
    ("₹79", 79, 99, 20),
    ("₹199", 179, 299, 40),
    ("₹299", 179, 299, 40),
    ("₹599", 300, 599, 50),
    ("₹150", 98, 150, 35),
    ("₹270", 149, 270, 45),
    ("₹320", 208, 320, 35),
]

# यूनिक प्लान (डुप्लीकेट हटाकर) - बटन के लिए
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
    """UPI QR कोड बनाएं"""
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
    # यूज़र सेव करें
    cur.execute(
        "INSERT OR REPLACE INTO users (user_id, first_name, username) VALUES (?, ?, ?)",
        (user.id, user.first_name, user.username or "")
    )
    conn.commit()

    # 2 इमेज भेजें (URL को अपनी इमेज से बदलें)
    img1 = "https://raw.githubusercontent.com/your-username/your-repo/main/images/image1.jpg"
    img2 = "https://raw.githubusercontent.com/your-username/your-repo/main/images/image2.jpg"

    await update.message.reply_photo(photo=img1)
    await update.message.reply_photo(photo=img2)

    # मुख्य मैसेज
    text = (
        f"🎬 *Top Indian Collection*\n"
        f"📦 *1 Lakh Pack Collection Upload*\n"
        f"🔥 *Go and Enjoy Watch Now*\n\n"
        f"👋 Hello *{user.first_name}*\n\n"
        f"👇 *Choose a Plan Below* 👇\n"
        f"💥 💥 💥"
    )

    # बटन कीबोर्ड बनाएं
    keyboard = []
    # पहली 4 बटन एक लाइन में
    row1 = []
    for i in range(4):
        label, real, cross, disc = UNIQUE_PLANS[i]
        row1.append(InlineKeyboardButton(
            f"₹{cross} → ₹{real} ({disc}% OFF)", 
            callback_data=f"plan_{real}_{cross}_{disc}"
        ))
    keyboard.append(row1)

    # अगले 4 बटन एक लाइन में
    row2 = []
    for i in range(4, 8):
        label, real, cross, disc = UNIQUE_PLANS[i]
        row2.append(InlineKeyboardButton(
            f"₹{cross} → ₹{real} ({disc}% OFF)", 
            callback_data=f"plan_{real}_{cross}_{disc}"
        ))
    keyboard.append(row2)

    # How to buy + Support
    keyboard.append([
        InlineKeyboardButton("📖 How to Buy", callback_data="howtobuy"),
        InlineKeyboardButton("🆘 Support", callback_data="support")
    ])

    # PROOF बटन
    keyboard.append([
        InlineKeyboardButton("📸 PROOF", callback_data="proof")
    ])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")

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

        # प्लान डिटेल मैसेज
        text = (
            f"━━━━━━━━━━━━━━━\n"
            f"🔥 *{discount}% OFF*\n"
            f"🏷 MRP: ₹{cross_price} → ₹{real_price}\n"
            f"💸 You Save: ₹{save} ({discount}% OFF)\n"
            f"━━━━━━━━━━━━━━━\n\n"
            f"✨ *1 Lakh Pack Collection* ✨\n"
            f"━━━━━━━━━━━━━━━\n"
            f"📌 Full Collection Access\n"
            f"💰 Price: ₹{cross_price} → *₹{real_price}* ({discount}% OFF)\n"
            f"━━━━━━━━━━━━━━━\n\n"
            f"⬇️ *Neeche tap karke pay karein aur turant apna ID paayein!*"
        )

        keyboard = [
            [InlineKeyboardButton("💳 Pay Now • Secure UPI", callback_data=f"pay_{real_price}_{cross_price}_{discount}")],
            [InlineKeyboardButton("🔙 Back", callback_data="back_to_plans")]
        ]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    elif data.startswith("pay_"):
        parts = data.split("_")
        real_price = int(parts[1])
        cross_price = int(parts[2])
        discount = int(parts[3])
        save = cross_price - real_price

        # QR जनरेट करें
        qr_buf = generate_qr(real_price)

        caption = (
            f"🔥 *{discount}% OFF*\n"
            f"🏷 MRP: ₹{cross_price} → ₹{real_price}  (You Save ₹{save})\n"
            f"━━━━━━━━━━━━━━━\n"
            f"💳 *Scan & Pay Securely* ✨\n"
            f"━━━━━━━━━━━━━━━\n"
            f"💰 Amount: *₹{real_price}*\n"
            f"💳 UPI: `{UPI_ID}`\n"
            f"━━━━━━━━━━━━━━━\n\n"
            f"📱 Kisi bhi UPI app se ye QR scan karein\n"
            f"✔️ Amount ₹{real_price} automatically fill ho jayega\n"
            f"📱 Payment ke baad *Verify Payment* par tap karein aur screenshot bhejein"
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
            parse_mode="Markdown"
        )

    elif data.startswith("verify_"):
        amount = data.split("_")[1]
        context.user_data["pending_amount"] = amount
        context.user_data["awaiting_screenshot"] = True

        text = (
            f"📱 *Kripya apna payment screenshot ab bhejein*\n\n"
            f"Dhyan rakhein ki transaction ID saaf dikh rahi ho.\n\n"
            f"💰 Amount: ₹{amount}"
        )
        keyboard = [[InlineKeyboardButton("❌ Cancel", callback_data="cancel_verify")]]
        await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

    elif data == "back_to_plans":
        # वापस प्लान लिस्ट पर
        await query.message.delete()
        await start(update, context)

    elif data == "cancel_verify":
        context.user_data["awaiting_screenshot"] = False
        context.user_data["pending_amount"] = None
        await query.edit_message_text("❌ Verification cancelled. /start se dobara try karein.")

    elif data == "howtobuy":
        await query.answer("📖 Payment ke liye plan select karein, QR scan karein, phir Verify Payment par tap karein.", show_alert=True)

    elif data == "support":
        await query.answer("🆘 Support ke liye admin se contact karein: @YourSupportUsername", show_alert=True)

    elif data == "proof":
        await query.answer("📸 Payment proof ke liye screenshot bhejein verification ke dauran.", show_alert=True)

# ========== स्क्रीनशॉट हैंडलर ==========
async def handle_screenshot(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("awaiting_screenshot"):
        return

    user = update.effective_user
    amount = context.user_data.get("pending_amount", "N/A")
    photo = update.message.photo[-1]

    # एडमिन चैनल पर भेजें
    caption = (
        f"🆕 *New Payment Verification Request*\n\n"
        f"👤 User: {user.first_name}\n"
        f"🆔 ID: `{user.id}`\n"
        f"📛 Username: @{user.username or 'N/A'}\n"
        f"💰 Amount: ₹{amount}\n\n"
        f"⬇️ *Approve ya Reject karein*"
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
        parse_mode="Markdown"
    )

    # यूज़र को पुष्टि
    await update.message.reply_text(
        "✅ Screenshot receive ho gaya! Admin verify karega, thoda intezaar karein."
    )

    context.user_data["awaiting_screenshot"] = False

# ========== एडमिन अप्रूव/रिजेक्ट ==========
async def admin_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    # सिर्फ एडमिन ही एक्शन कर सके
    if query.from_user.id != ADMIN_ID:
        await query.answer("⛔ Aap admin nahi hain!", show_alert=True)
        return

    data = query.data
    parts = data.split("_")
    action = parts[0]
    user_id = int(parts[1])
    amount = parts[2]

    if action == "approve":
        # यूज़र को लिंक भेजें (अपना लिंक डालें)
        link = "https://t.me/your_channel_link"  # यहाँ अपना लिंक बदलें
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=(
                    f"🎉 *Payment Approved!*\n\n"
                    f"💰 Amount: ₹{amount}\n"
                    f"🔗 *Aapka Link:* {link}\n\n"
                    f"Enjoy! 🎬"
                ),
                parse_mode="Markdown"
            )
        except Exception:
            pass
        await query.edit_message_caption(
            caption=query.message.caption + "\n\n✅ *APPROVED*",
            parse_mode="Markdown"
        )

    elif action == "reject":
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=(
                    f"❌ *Payment Rejected*\n\n"
                    f"💰 Amount: ₹{amount}\n"
                    f"Aapka payment verify nahi ho paya. Kripya sahi screenshot bhejein ya support se contact karein."
                ),
                parse_mode="Markdown"
            )
        except Exception:
            pass
        await query.edit_message_caption(
            caption=query.message.caption + "\n\n❌ *REJECTED*",
            parse_mode="Markdown"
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

    text = f"📊 *Total Users: {len(rows)}*\n\n"
    for i, (uid, name, uname, ts) in enumerate(rows[:50], 1):
        text += f"{i}. {name} | @{uname or 'N/A'} | `{uid}`\n"

    if len(rows) > 50:
        text += f"\n... aur {len(rows)-50} users"

    await update.message.reply_text(text, parse_mode="Markdown")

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