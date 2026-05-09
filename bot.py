from dotenv import load_dotenv
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ConversationHandler, ContextTypes
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
import asyncio
import logging
import csv
import os
import telegram.ext

# --- የ Python 3.14 ማስተካከያ ---
from telegram.ext import ApplicationBuilder
telegram.ext._applicationbuilder.JobQueue = type(None)
# ----------------------------


load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
CHAPA_URL = os.getenv("CHAPA_LINK")

# የደረጃዎች ስያሜ
NAME, AGE, COURSE, PHONE, EMAIL, PAYMENT_SCREENSHOT, BROADCAST_TEXT, BROADCAST_MEDIA = range(
    8)

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# --- ዋና ተግባራት ---


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id == ADMIN_ID:
        reply_keyboard = [
            ['📊 የተመዘገቡ ተማሪዎች (CSV)', '📢 ማስታወቂያ ላክ'],
            ['📈 አጠቃላይ ተማሪዎች']
        ]
        await update.message.reply_text(
            "እንኳን ደህና መጡ አድሚን! የ Aser Production ዳሽቦርድ ዝግጁ ነው።",
            reply_markup=ReplyKeyboardMarkup(
                reply_keyboard, resize_keyboard=True)
        )
        return ConversationHandler.END

    await update.message.reply_text("እንኳን ወደ Aser Production መመዝገቢያ ቦት በደህና መጡ።\nለመመዝገብ እባክዎ ሙሉ ስምዎን ያስገቡ፡")
    return NAME


async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['name'] = update.message.text
    await update.message.reply_text("እባክዎ ዕድሜዎን ያስገቡ፡")
    return AGE


async def get_age(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['age'] = update.message.text
    reply_keyboard = [['Graphics', 'Video editing'],
                      ['SMM', 'Content Creation']]
    await update.message.reply_text("የሚፈልጉትን የኮርስ አይነት ይምረጡ፡", reply_markup=ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=True, resize_keyboard=True))
    return COURSE


async def get_course(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['course'] = update.message.text
    await update.message.reply_text("እባክዎ ስልክ ቁጥርዎን ያስገቡ (በ 09፣ 07 ወይም +251 ይጀምሩ)፦")
    return PHONE


async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    phone = update.message.text
    if phone.startswith(('09', '07', '+251')):
        context.user_data['phone'] = phone
        await update.message.reply_text("እባክዎ የኢሜይል አድራሻዎን ያስገቡ (Mandatory):")
        return EMAIL
    await update.message.reply_text("ስህተት፡ እባክዎ ትክክለኛ የኢትዮጵያ ስልክ ቁጥር ያስገቡ፦")
    return PHONE


async def get_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['email'] = update.message.text
    payment_msg = (
        f"ለመጨረሻ ደረጃ ዝግጁ ነዎት!\n\n"
        f"የኮርስ ክፍያ በ Telebirr (0991076523) ወይም በ Chapa መክፈል ይችላሉ።\n"
        f"የChapa መክፈያ ሊንክ፡ {CHAPA_URL}\n\n"
        f"እባክዎ ከከፈሉ በኋላ የከፈሉበትን **Screenshot** እዚህ ይላኩ።"
    )
    await update.message.reply_text(payment_msg, reply_markup=None)
    return PAYMENT_SCREENSHOT


async def confirm_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_data = context.user_data
    user_id = update.effective_user.id

    # መረጃውን በ CSV ፋይል ውስጥ ማስቀመጥ
    file_exists = os.path.isfile('database.csv')
    with open('database.csv', mode='a', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        if not file_exists:
            writer.writerow(['ID', 'Name', 'Age', 'Course', 'Phone', 'Email'])
        writer.writerow([user_id, user_data['name'], user_data['age'],
                        user_data['course'], user_data['phone'], user_data['email']])

    # ለአድሚኑ ማሳወቅ
    admin_msg = (
        f"🔔 **አዲስ ተማሪ ተመዝግቧል!**\n\n"
        f"👤 ስም: {user_data['name']}\n"
        f"📚 ኮርስ: {user_data['course']}\n"
        f"📞 ስልክ: {user_data['phone']}\n"
        f"📧 ኢሜይል: {user_data['email']}"
    )
    # የላከውን Screenshot ለአድሚኑ ማስተላለፍ
    await context.bot.send_photo(chat_id=ADMIN_ID, photo=update.message.photo[-1].file_id, caption=admin_msg)

    await update.message.reply_text("እናመሰግናለን! ክፍያዎ ተረጋግጦ በቅርቡ እናገኝዎታለን።")
    return ConversationHandler.END

# --- Broadcast (ማስታወቂያ) ተግባራት ---


async def start_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("ለሁሉም ተማሪዎች የሚተላለፈውን መልዕክት (ጽሁፍ፣ ፎቶ ወይም ቪዲዮ) ይላኩ።\nለመሰረዝ 'cancel' ይበሉ")
    return BROADCAST_MEDIA


async def send_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # መጀመሪያ ሁሉንም የተማሪዎች ID ከ CSV ማግኘት
    user_ids = set()
    if os.path.exists('database.csv'):
        with open('database.csv', mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                user_ids.add(int(row['ID']))

    count = 0
    for uid in user_ids:
        try:
            if update.message.text:
                await context.bot.send_message(chat_id=uid, text=update.message.text)
            elif update.message.photo:
                await context.bot.send_photo(chat_id=uid, photo=update.message.photo[-1].file_id, caption=update.message.caption)
            elif update.message.video:
                await context.bot.send_video(chat_id=uid, video=update.message.video.file_id, caption=update.message.caption)
            count += 1
        except Exception as e:
            print(f"Failed to send to {uid}: {e}")

    await update.message.reply_text(f"ማስታወቂያው ለ {count} ተማሪዎች ተልኳል።")
    return ConversationHandler.END

# --- አድሚን ዳሽቦርድ ተግባራት ---


async def send_csv(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id == ADMIN_ID:
        if os.path.exists('database.csv'):
            await update.message.reply_document(document=open('database.csv', 'rb'), filename="students_list.csv")
        else:
            await update.message.reply_text("እስካሁን የተመዘገበ ተማሪ የለም።")


async def total_students(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id == ADMIN_ID:
        if os.path.exists('database.csv'):
            with open('database.csv', mode='r', encoding='utf-8') as file:
                count = sum(1 for row in csv.reader(file)) - 1
            await update.message.reply_text(f"እስካሁን በአጠቃላይ {count} ተማሪዎች ተመዝግበዋል።")
        else:
            await update.message.reply_text("እስካሁን የተመዘገበ ተማሪ የለም።")


def main():
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    except:
        pass

    application = Application.builder().token(TOKEN).job_queue(None).build()

    # የተማሪዎች መመዝገቢያ Conversation
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start), MessageHandler(
            filters.TEXT & ~filters.COMMAND & ~filters.Regex('^(📊|📢|📈)'), start)],
        states={
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            AGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_age)],
            COURSE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_course)],
            PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone)],
            EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_email)],
            PAYMENT_SCREENSHOT: [MessageHandler(filters.PHOTO, confirm_payment)],
        },
        fallbacks=[CommandHandler('start', start)],
    )

    # የአድሚን Broadcast Conversation
    broadcast_handler = ConversationHandler(
        entry_points=[MessageHandler(filters.Regex(
            '^📢 ማስታወቂያ ላክ$'), start_broadcast)],
        states={
            BROADCAST_MEDIA: [MessageHandler(filters.ALL & ~filters.COMMAND, send_broadcast)],
        },
        fallbacks=[CommandHandler('start', start)],
    )

    application.add_handler(conv_handler)
    application.add_handler(broadcast_handler)
    application.add_handler(MessageHandler(
        filters.Regex(r'^📊 የተመዘገቡ ተማሪዎች \(CSV\)$'), send_csv))
    application.add_handler(MessageHandler(
        filters.Regex(r'^📈 አጠቃላይ ተማሪዎች$'), total_students))

    print("Aser Production ቦት በተሳካ ሁኔታ ተነስቷል...")
    application.run_polling(close_loop=False)


if __name__ == '__main__':
    main()
