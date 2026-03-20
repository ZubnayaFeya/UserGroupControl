import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from config import BOT_TOKEN, ADMIN_ID
from database import Database

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
db = Database()


@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    await message.answer(
        "Привет! Я бот для сбора подписчиков.\n\n"
        "Используйте /chats для просмотра чатов, где я администратор\n"
        "Используйте /collect для сбора подписчиков (выберите чат)\n"
        "Используйте /stats для статистики"
    )


@dp.message(Command("chats"))
async def show_admin_chats(message: Message):
    """Показать чаты, где бот — администратор"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет прав для выполнения этой команды.")
        return

    chats = db.get_admin_chats()
    if not chats:
        await message.answer("Я не администратор ни в одном чате/канале.")
        return

    response = "📋 Чаты, где я — администратор:\n\n"
    for chat in chats:
        chat_id, title, added_date = chat
        response += f"• {title} (ID: {chat_id})\n"

    await message.answer(response)


@dp.message(Command("collect"))
async def select_chat_for_collection(message: Message):
    """Выбор чата для сбора подписчиков"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет прав для выполнения этой команды.")
        return

    chats = db.get_admin_chats()
    if not chats:
        await message.answer("Сначала добавьте меня как администратора в какой‑либо чат/канал!")
        return

    # Создаём клавиатуру с кнопками для каждого чата
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=chat[1], callback_data=f"collect_{chat[0]}")]
        for chat in chats
    ])

    await message.answer("Выберите чат для сбора подписчиков:", reply_markup=keyboard)


@dp.callback_query(F.data.startswith("collect_"))
async def start_collection_from_callback(callback: types.CallbackQuery):
    """Запуск сбора подписчиков из выбранного чата"""
    chat_id = int(callback.data.split("_")[1])

    await callback.message.answer(f"Начинаю сбор подписчиков из чата {chat_id}...")

    try:
        count = await collect_subcribers(chat_id)
        await callback.message.answer(f"Сбор завершён! Добавлено {count} подписчиков.")
    except Exception as e:
        logger.error(f"Ошибка при сборе подписчиков: {e}")
        await callback.message.answer("Произошла ошибка при сборе подписчиков.")

    await callback.answer()


async def collect_subcribers(target_chat_id: int) -> int:
    """Сбор подписчиков из указанного чата"""
    count = 0
    try:
        async for member in bot.get_chat_members(chat_id=target_chat_id):
            if member.user.is_bot or member.user.is_deleted:
                continue

            user_data = {
                'user_id': member.user.id,
                'username': member.user.username,
                'first_name': member.user.first_name,
                'last_name': member.user.last_name,
                'chat_id': target_chat_id
            }

            success = db.add_subscriber(**user_data)
            if success:
                count += 1
                logger.info(f"Добавлен подписчик: {member.user.full_name}")

        logger.info(f"Сбор подписчиков из {target_chat_id} завершён")
    except Exception as e:
        logger.error(f"Ошибка при сборе подписчиков из {target_chat_id}: {e}")
        raise

    return count


@dp.chat_member()
async def track_admin_status(event: types.ChatMemberUpdated):
    """Отслеживание назначения/снятия прав администратора"""
    # Проверяем, что событие касается нашего бота
    my_bot_info = await bot.me
    if (
            event.chat.type in ['group', 'supergroup', 'channel']
            and event.new_chat_member.user.id == my_bot_info.id
    ):
        # Бот назначен администратором
        if event.new_chat_member.status in ['administrator', 'creator']:
            db.add_admin_chat(event.chat.id, event.chat.title or event.chat.username)
            logger.info(f"Бот добавлен как администратор в чат: {event.chat.title}")
        # Права администратора сняты
        elif event.old_chat_member and event.old_chat_member.status in ['administrator', 'creator']:
            db.remove_admin_chat(event.chat.id)
            logger.info(f"Права администратора сняты в чате: {event.chat.title}")


@dp.message(Command("get_subcribers"))
async def get_subcribers(message: Message):
    """Команда для получения списка всех подписчиков (только для администратора)"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет прав для выполнения этой команды.")
        return

    subcribers = db.get_all_subcribers()
    if not subcribers:
        await message.answer("Список подписчиков пуст.")
        return

    response = "📋 Список подписчиков:\n\n"
    for user in subcribers:
        user_id, username, first_name, last_name, chat_id, joined_date = user
        name = f"{first_name or ''} {last_name or ''}".strip() or "Не указано"
        username_text = f"@{username}" if username else "Нет username"
        response += f"• ID: {user_id}\n"
        response += f"  Имя: {name}\n"
        response += f"  Username: {username_text}\n"
        response += f"  Чат ID: {chat_id}\n"
        response += f"  Дата подписки: {joined_date}\n\n"

    # Разбиваем сообщение на части, если оно слишком длинное
    if len(response) > 4096:
        for x in range(0, len(response), 4096):
            await message.answer(response[x:x + 4096])
    else:
        await message.answer(response)


@dp.message(Command("stats"))
async def get_stats(message: Message):
    """Команда для получения статистики (только для администратора)"""
    if message.from_user.id != ADMIN_ID:
        await message.answer("У вас нет прав для выполнения этой команды.")
        return
    count = db.get_subscriber_count()
    await message.answer(f"📊 Статистика:\nВсего подписчиков: {count}")


async def main():
    """Основная функция запуска бота"""
    logger.info("Бот запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
