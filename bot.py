import os
import re
import requests
from urllib.parse import urlparse
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

TOKEN = os.getenv("BOT_TOKEN")
ALLOWED_USERS = set()  # مثلا: {123456789}

def get_filename_from_response(resp, url):
    cd = resp.headers.get("Content-Disposition", "")
    m = re.search(r'filename\*?="?[^"]*"?', cd, re.IGNORECASE)
    if m:
        name = m.group(0).split("=", 1)[1].strip('";')
        name = name.replace("UTF-8''", "")
        return name
    path = urlparse(url).path
    base = os.path.basename(path) or "download.bin"
    return base

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "سلام رقیه! لینک رو با دستور زیر بفرست:\n"
        "/download https://example.com/file.zip\n\n"
        "فایل‌های تا 2GB رو مستقیم برات می‌فرستم."
    )

def user_allowed(user_id: int) -> bool:
    return not ALLOWED_USERS or user_id in ALLOWED_USERS

async def download(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not user_allowed(user_id):
        await update.message.reply_text("دسترسی نداری به این بات.")
        return

    if not context.args:
        await update.message.reply_text("لطفاً لینک رو بعد از دستور /download بفرست.")
        return

    url = context.args[0].strip()
    await update.message.reply_text("در حال دانلود... لطفاً صبر کن ✅")

    temp_path = None
    try:
        resp = requests.get(url, stream=True, timeout=30)
        resp.raise_for_status()
        filename = get_filename_from_response(resp, url)

        temp_path = os.path.join(".", filename)
        size = 0
        with open(temp_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 256):
                if chunk:
                    f.write(chunk)
                    size += len(chunk)
                    if size > 2 * 1024 * 1024 * 1024:
                        raise ValueError("حجم فایل بیشتر از محدودیت ارسال تلگرامه.")

        with open(temp_path, "rb") as f:
            await update.message.reply_document(
                document=f,
                caption=f"دانلود شد: {filename}",
                parse_mode=ParseMode.HTML
            )

    except requests.exceptions.RequestException as e:
        await update.message.reply_text(f"خطا در دانلود: {e}")
    except ValueError as e:
        await update.message.reply_text(str(e) + "\nمی‌تونم فایل رو روی سرور ذخیره کنم و لینکش رو بدم.")
    except Exception as e:
        await update.message.reply_text(f"یک خطا رخ داد: {e}")
    finally:
        try:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)
        except:
            pass

def main():
    token = TOKEN or ""
    if not token:
        raise RuntimeError("BOT_TOKEN تنظیم نشده. در Railway مقداردهی کن.")
    app = ApplicationBuilder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("download", download))
    app.run_polling()

if __name__ == "__main__":
    main()
