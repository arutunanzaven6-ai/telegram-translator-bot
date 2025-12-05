import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
from deep_translator import GoogleTranslator

# 🔇 Подавляем шумные логи httpx
logging.getLogger("httpx").setLevel(logging.WARNING)

TOKEN = "8282877402:AAEgrRz1u7S5gdaKoIAOJQy-6vjq_bsG7O4"

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

SUPPORTED_LANGS = {
    'en': 'Английский',
    'ru': 'Русский',
    'de': 'Немецкий',
    'fr': 'Французский',
    'es': 'Испанский',
}

# Словарь для хранения целевого языка пользователя
user_target_lang = {}

# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========

async def show_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает главное меню с выбором языка."""
    keyboard = [
        [InlineKeyboardButton("🔤 Английский", callback_data="set_lang_en")],
        [InlineKeyboardButton("🔤 Русский", callback_data="set_lang_ru")],
        [InlineKeyboardButton("🌐 Все языки", callback_data="show_langs")],
        [InlineKeyboardButton("❓ Помощь", callback_data="show_help")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    if update.callback_query:
        await update.callback_query.message.edit_text("Выберите действие:", reply_markup=reply_markup)
    else:
        await update.message.reply_text("Выберите действие:", reply_markup=reply_markup)

async def show_translation_interface(update: Update, context: ContextTypes.DEFAULT_TYPE, lang_code: str):
    """Показывает интерфейс после выбора языка."""
    lang_name = SUPPORTED_LANGS.get(lang_code, lang_code.upper())
    user_target_lang[update.effective_user.id] = lang_code
    keyboard = [
        [InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")],
        [InlineKeyboardButton("❓ Помощь", callback_data="show_help")],
        [InlineKeyboardButton("🌐 Языки", callback_data="show_langs")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    if isinstance(update, Update) and update.callback_query:
        await update.callback_query.message.edit_text(
            f"✅ Выбран перевод на **{lang_name}**.\n\n"
            "Отправьте текст — я его переведу.",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text(
            f"✅ Выбран перевод на **{lang_name}**.\n\n"
            "Отправьте текст — я его переведу.",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )

# ========== ОБРАБОТЧИКИ ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await show_main_menu(update, context)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "Я бот-переводчик 🌍\n\n"
        "🔹 Отправьте любой текст — я переведу его.\n"
        "🔹 Используйте команды:\n"
        "   /en — перевод на английский\n"
        "   /ru — перевод на русский\n"
        "   /de, /fr, /es — другие языки\n"
        "   /langs — список языков\n"
        "   /start — главное меню"
    )
    if update.callback_query:
        await update.callback_query.message.edit_text(text)
    else:
        await update.message.reply_text(text)

async def langs_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lang_list = "\n".join(f"`/{code}` — {name}" for code, name in sorted(SUPPORTED_LANGS.items()))
    text = f"Поддерживаемые языки:\n\n{lang_list}"
    if update.callback_query:
        await update.callback_query.message.edit_text(text, parse_mode="Markdown")
    else:
        await update.message.reply_text(text, parse_mode="Markdown")

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    user_id = query.from_user.id

    if data == "back_to_main":
        await show_main_menu(update, context)
    elif data.startswith("set_lang_"):
        lang_code = data.replace("set_lang_", "")
        await show_translation_interface(update, context, lang_code)
    elif data == "show_help":
        await help_command(update, context)
    elif data == "show_langs":
        await langs_command(update, context)
    else:
        await query.message.reply_text("Неизвестное действие.")

# ========== ОБРАБОТКА КОМАНД ЯЗЫКОВ ==========

async def set_language_via_command(update: Update, context: ContextTypes.DEFAULT_TYPE, lang_code: str):
    if lang_code not in SUPPORTED_LANGS:
        await update.message.reply_text("Этот язык пока не поддерживается.")
        return
    await show_translation_interface(update, context, lang_code)

# Генерируем обработчики для каждого языка
async def cmd_en(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await set_language_via_command(update, context, 'en')

async def cmd_ru(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await set_language_via_command(update, context, 'ru')

async def cmd_de(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await set_language_via_command(update, context, 'de')

async def cmd_fr(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await set_language_via_command(update, context, 'fr')

async def cmd_es(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await set_language_via_command(update, context, 'es')

# ========== ОБРАБОТКА ТЕКСТА ==========

async def handle_translation_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if not text:
        return

    user_id = update.effective_user.id
    target_lang = user_target_lang.get(user_id)

    if not target_lang:
        # Автоопределение: если текст на русском → англ, иначе → русский
        try:
            detected = GoogleTranslator(source='auto', target='en').detect(text)
            if detected == 'ru':
                target_lang = 'en'
            else:
                target_lang = 'ru'
        except:
            target_lang = 'en'

    try:
        result = GoogleTranslator(source='auto', target=target_lang).translate(text)
        await update.message.reply_text(result)
    except Exception as e:
        logger.error(f"Ошибка перевода: {e}")
        await update.message.reply_text("❌ Не удалось перевести. Попробуйте ещё раз.")

# ========== MAIN ==========

def main():
    app = Application.builder().token(TOKEN).build()

    # Команды
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("langs", langs_command))
    app.add_handler(CommandHandler("en", cmd_en))
    app.add_handler(CommandHandler("ru", cmd_ru))
    app.add_handler(CommandHandler("de", cmd_de))
    app.add_handler(CommandHandler("fr", cmd_fr))
    app.add_handler(CommandHandler("es", cmd_es))

    # Кнопки
    app.add_handler(CallbackQueryHandler(button_handler))

    # Текст
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_translation_request))

    print("✅ Бот запущен!")
    app.run_polling()

if __name__ == '__main__':
    main()
    
