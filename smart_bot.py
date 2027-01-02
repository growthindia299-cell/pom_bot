import os
import asyncio
import hashlib
import re
import sys
from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError

# ===== CONFIG (Railway Variables) =====
API_ID = int(os.environ.get("API_ID", 34783446))
API_HASH = os.environ.get("API_HASH", "c1da051b38797498a32805f762c36bd3")
STRING_SESSION = os.environ.get("STRING_SESSION", "")
SOURCE_CHANNEL = int(os.environ.get("SOURCE_CHANNEL", -1005878450696))
TARGET_CHANNEL = int(os.environ.get("TARGET_CHANNEL", -1003688356129))
GAP_DELAY = int(os.environ.get("GAP_DELAY", 20))       # 20s gap after batch
BATCH_SIZE = int(os.environ.get("BATCH_SIZE", 10))     # 10 CCs per batch

# ===== BLOCK BINS =====
BLOCK_BINS = {
    "440066", "453201", "497171", "431195", "411146", "525849", "453924",
    "492913", "454638", "465865", "461785", "437401", "404924", "455600",
    "483583", "445444", "450065", "428550", "402911", "421494", "486483",
    "511796", "520976", "516921", "554042", "400843", "522401", "417363",
    "530436", "441014", "545147", "540132", "535081", "5392047", "543484",
    "559728", "457226", "466582", "485358", "592333", "528181", "431322",
    "550568", "465487", "462436", "417878", "404247", "516815", "468040",
    "532541", "457224", "539305", "430451", "521152", "489364", "554702",
    "549041", "483074", "457227", "543891", "444111", "466582", "489358",
    "408383", "419327", "412998", "554027", "412329", "440768", "401711"
}

# ===== SETUP =====
client = TelegramClient(StringSession(STRING_SESSION), API_ID, API_HASH)

posted = set()
dup_file = "posted_cc.txt"
if os.path.exists(dup_file):
    with open(dup_file) as f:
        posted = set(line.strip() for line in f)

cc_regex = re.compile(
    r'(\d{16})\s*\|\s*(\d{1,2})\s*\|\s*(\d{2,4})\s*\|\s*(\d{3,4})',
    re.IGNORECASE
)

# ===== STATE =====
msg_counter = 0
pending_ccs = []           # <-- BUFFER: yaha CCs jama hote hain
buffer_lock = asyncio.Lock()
posted_lock = asyncio.Lock()

# ===== SOURCE HANDLER: sirf collect karo, bhejo mat =====
@client.on(events.NewMessage(chats=SOURCE_CHANNEL))
async def handler(event):
    if not event.text:
        return

    matches = cc_regex.findall(event.text)
    if not matches:
        return

    for match in matches:
        try:
            if len(match) < 4:
                continue
            card_number, month, year, cvv = [m.strip() for m in match[:4]]
            prefix6 = card_number[:6]

            if not card_number.startswith('4'):
                print(f"⛔ Non-Visa skipped: {prefix6}")
                continue

            if prefix6 in BLOCK_BINS:
                print(f"⛔ Blocked BIN: {prefix6}")
                continue

            card_hash = hashlib.md5(card_number.encode()).hexdigest()
            async with posted_lock:
                if card_hash in posted:
                    print(f"♻️ Duplicate: {prefix6}")
                    continue
                posted.add(card_hash)
                with open(dup_file, "a") as f:
                    f.write(card_hash + "\n")

            full_cc = f"{card_number}|{month}|{year}|{cvv}"

            async with buffer_lock:
                pending_ccs.append(full_cc)
                buf_len = len(pending_ccs)

            print(f"📥 Buffered: {prefix6}***  [{buf_len}/{BATCH_SIZE}]")

        except Exception as e:
            print(f"❌ Parse error: {e}")
            continue

# ===== SENDER LOOP: batch full hone par flush =====
async def sender_loop():
    global msg_counter
    print("📤 Sender loop started (waiting for batches...)")
    while True:
        try:
            batch = []
            async with buffer_lock:
                if len(pending_ccs) >= BATCH_SIZE:
                    batch = pending_ccs[:BATCH_SIZE]
                    del pending_ccs[:BATCH_SIZE]

            if batch:
                print(f"\n📤 FLUSHING batch of {len(batch)} CCs (one-by-one)...")
                for cc in batch:
                    try:
                        await client.send_message(TARGET_CHANNEL, cc)
                        msg_counter += 1
                        print(f"✅ SENT [{msg_counter}]: {cc[:10]}***")
                        # ❌ koi delay nahi — turant next CC

                    except FloodWaitError as e:
                        print(f"⏳ FloodWait: {e.seconds}s")
                        await asyncio.sleep(e.seconds + 5)
                        try:
                            await client.send_message(TARGET_CHANNEL, cc)
                            msg_counter += 1
                            print(f"✅ SENT (retry) [{msg_counter}]: {cc[:10]}***")
                        except Exception as e2:
                            print(f"❌ Retry failed: {e2}")
                    except Exception as e:
                        print(f"❌ Send error: {e}")

                # ✅ Batch complete → 20s gap
                print(f"⏳ Batch done. Waiting {GAP_DELAY}s...")
                await asyncio.sleep(GAP_DELAY)
                print("▶️ Ready for next batch")
            else:
                # Buffer full nahi hai, thoda wait karo
                await asyncio.sleep(0.3)

        except Exception as e:
            print(f"❌ Sender loop error: {e}")
            await asyncio.sleep(1)

# ===== STARTUP MESSAGE =====
async def send_startup_message():
    try:
        await client.send_message(
            TARGET_CHANNEL,
            "🤖 Bot is working! 🚀\n\n"
            f"✅ Collects {BATCH_SIZE} CCs, then flushes ALL at once\n"
            f"✅ Waits {GAP_DELAY}s between batches\n"
            "✅ No /chk prefix, no deletion"
        )
        print("✅ Startup message sent!")
    except Exception as e:
        print(f"⚠️ Startup msg failed: {e}")

# ===== MAIN =====
async def main():
    print("=" * 50)
    print("🚀 BOT STARTING...")
    print("=" * 50)

    await client.start()
    me = await client.get_me()
    print(f"🤖 Connected: {me.first_name} (@{me.username})")

    try:
        await client.get_entity(SOURCE_CHANNEL)
        print(f"✅ Source channel accessible: {SOURCE_CHANNEL}")
    except Exception as e:
        print(f"⚠️ Source error: {e}")

    try:
        await client.get_entity(TARGET_CHANNEL)
        print(f"✅ Target channel accessible: {TARGET_CHANNEL}")
    except Exception as e:
        print(f"⚠️ Target error: {e}")

    await send_startup_message()

    print("=" * 50)
    print("🤖 BOT IS RUNNING!")
    print("=" * 50)

    # Sender loop ko background me start karo
    asyncio.create_task(sender_loop())

    await client.run_until_disconnected()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)
