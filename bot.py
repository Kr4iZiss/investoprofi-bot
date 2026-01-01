import os
from uuid import uuid4

from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardRemove
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# Шаги диалога оформления заявки
(
    ORDER_CLIENT_NAME,
    ORDER_SERVICE_TYPE,
    ORDER_VOLUME,
) = range(3)

# Псевдо-база заявок в памяти {order_id: {fields}}
ORDERS = {}

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "Привет! Это бот проекта «ИнвестоПрофи».\n\n"
        "Я помогу оформить заявку и узнать её статус.\n"
        "Команды:\n"
        "/new_order – создать новую заявку\n"
        "/status – проверить статус заявки\n"
        "/help – подробная справка"
    )
    await update.message.reply_text(text)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "Справка:\n\n"
        "/start – краткое описание бота\n"
        "/new_order – пошаговое создание новой заявки клиента\n"
        "/status – узнать текущий статус заявки по её ID\n\n"
        "Бот автоматизирует часть бизнес-процесса «ИнвестоПрофи»: "
        "регистрацию заявок, информирование клиента и передачу данных в дашборд."
    )
    await update.message.reply_text(text)


# --- Диалог создания заявки ---

async def new_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Давайте создадим новую заявку.\n\n"
        "1/3. Введите, пожалуйста, ваше ФИО:"
    )
    return ORDER_CLIENT_NAME


async def order_client_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["client_name"] = update.message.text.strip()
    await update.message.reply_text(
        "2/3. Укажите тип услуги (например: доставка, хранение, экспресс‑доставка):"
    )
    return ORDER_SERVICE_TYPE


async def order_service_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["service_type"] = update.message.text.strip()
    await update.message.reply_text(
        "3/3. Укажите объём/количество (например: 10 паллет или 200 кг):"
    )
    return ORDER_VOLUME


async def order_volume(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["volume"] = update.message.text.strip()

    # Генерируем ID заявки
    order_id = str(uuid4())[:8]

    ORDERS[order_id] = {
        "client_name": context.user_data["client_name"],
        "service_type": context.user_data["service_type"],
        "volume": context.user_data["volume"],
        "status": "принята",
    }

    text = (
        "Заявка успешно создана!\n\n"
        f"ID заявки: {order_id}\n"
        f"Клиент: {ORDERS[order_id]['client_name']}\n"
        f"Услуга: {ORDERS[order_id]['service_type']}\n"
        f"Объём: {ORDERS[order_id]['volume']}\n"
        f"Статус: {ORDERS[order_id]['status']}\n\n"
        "Сохраните ID, чтобы отслеживать статус через команду /status."
    )

    await update.message.reply_text(text, reply_markup=ReplyKeyboardRemove())
    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Создание заявки отменено.", reply_markup=ReplyKeyboardRemove()
    )
    context.user_data.clear()
    return ConversationHandler.END


# --- Проверка статуса заявки ---

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text(
            "Чтобы узнать статус, укажите ID заявки.\n"
            "Пример: /status 1a2b3c4d"
        )
        return

    order_id = args[0].strip()
    order = ORDERS.get(order_id)

    if not order:
        await update.message.reply_text(
            "Заявка с таким ID не найдена. Проверьте правильность идентификатора."
        )
        return

    text = (
        f"Информация по заявке {order_id}:\n"
        f"Клиент: {order['client_name']}\n"
        f"Услуга: {order['service_type']}\n"
        f"Объём: {order['volume']}\n"
        f"Текущий статус: {order['status']}"
    )
    await update.message.reply_text(text)


def main():
    if not BOT_TOKEN:
        raise RuntimeError("8582672007:AAEp-pPShUeP8f6zTW-JPU8QhNk4XHql35Q.env")

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    # Диалог оформления заявки
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("new_order", new_order)],
        states={
            ORDER_CLIENT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, order_client_name)],
            ORDER_SERVICE_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, order_service_type)],
            ORDER_VOLUME: [MessageHandler(filters.TEXT & ~filters.COMMAND, order_volume)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(conv_handler)
    app.add_handler(CommandHandler("status", status_command))

    app.run_polling()


if __name__ == "__main__":
    main()