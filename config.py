import os
import io
import sqlite3
import qrcode
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
UPI_ID = os.getenv("UPI_ID", "growthindia299@oksbi")
CHANNEL_ID = int(os.getenv("CHANNEL_ID", "-1003758981914"))
ADMIN_ID = int(os.getenv("ADMIN_ID", "8281475034"))
PROOF_LINK = "https://t.me/+TZJyqcvIOtdmMDM1"

IMG1_URL = "https://raw.githubusercontent.com/growthindia299-cell/pom_bot/main/images/image1.jpg"
IMG2_URL = "https://raw.githubusercontent.com/growthindia299-cell/pom_bot/main/images/image2.jpeg"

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

# ========== 8 यूनिक रियल प्राइस प्लान ==========
PLANS = [
    (79, 20),
    (69, 20),
    (179, 40),
    (169, 50),
    (300, 35),
    (98, 35),
    (149, 45),
    (208, 35),
]

# ========== How to Buy स्टेप्स ==========
HOW_STEPS = [
    "📖 <b>How to Buy — Step 1/5</b>\n\n"
    "1️⃣ Neeche diye gaye plans me se apna pasandida plan chunein aur tap karein (jaise ₹79, ₹69, ₹179...).",

    "📖 <b>How to Buy — Step 2/5</b>\n\n"
    "2️⃣ Plan select karne ke baad <b>💳 Pay Now • Secure UPI</b> button par tap karein.",

    "📖 <b>How to Buy — Step 3/5</b>\n\n"
    "3️⃣ Ek QR code aur UPI ID (<code>growthindia299@oksbi</code>) dikhegi.\n"
    "Kisi bhi UPI app (GPay, PhonePe, Paytm) se QR scan karein ya UPI ID par pay karein. Amount automatically fill ho jayega.",

    "📖 <b>How to Buy — Step 4/5</b>\n\n"
    "4️⃣ Payment karne ke baad uska <b>Screenshot</b> lein.\n"
    "Dhyan rakhein ki Transaction ID saaf dikh rahi ho.",

    "📖 <b>How to Buy — Step 5/5</b>\n\n"
    "5️⃣ Bot par wapas aakar <b>✅ Verify Payment</b> par tap karein aur screenshot bhejein.\n"
    "Admin verify karte hi aapko turant ID/Link mil jayega! 🎉",
]

# ========== ट्रैकिंग / 8 मिनट ऑटो-डिलीट ==========
LAST_CB = {}
TRACKED_MSGS = {}
PENDING_PHOTO = {}
PENDING_PLAN = {}

def track_msg(user_id, chat_id, msg_id):
    TRACKED_MSGS.setdefault(user_id, []).append((chat_id, msg_id))

def reset_cleanup(job_queue, user_id):
    for j in job_queue.get_jobs_by_name(f"clean_{user_id}"):
        j.schedule_removal()
    job_queue.run_once(cleanup_job, when=480, data=user_id, name=f"clean_{user_id}")

async def cleanup_job(context):
    user_id = context.job.data
    msgs = TRACKED_MSGS.pop(user_id, [])
    for chat_id, msg_id in msgs:
        try:
            await context.bot.delete_message(chat_id=chat_id, message_id=msg_id)
        except Exception:
            pass

# ========== डायनामिक QR जनरेटर ==========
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
