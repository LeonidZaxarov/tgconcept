import os
import telebot
import time
import logging
import threading
import sqlite3
from datetime import datetime

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv('BOT_TOKEN')
if not BOT_TOKEN:
    logger.error("❌ BOT_TOKEN не найден!")
    exit(1)

bot = telebot.TeleBot(BOT_TOKEN)

# ========== БАЗА ДАННЫХ ==========

def init_database():
    """Инициализация базы данных"""
    try:
        conn = sqlite3.connect('events_bot.db', check_same_thread=False)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                step TEXT DEFAULT 'start',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                event_info TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("✅ База данных инициализирована")
    except Exception as e:
        logger.error(f"❌ Ошибка инициализации БД: {e}")

def get_user_step(user_id):
    """Получить шаг пользователя"""
    try:
        conn = sqlite3.connect('events_bot.db', check_same_thread=False)
        cursor = conn.cursor()
        cursor.execute('SELECT step FROM users WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return result[0]
        else:
            return 'start'
    except Exception as e:
        logger.error(f"❌ Ошибка получения шага пользователя: {e}")
        return 'start'

def create_or_update_user(user_id, username, first_name, step='start'):
    """Создать или обновить пользователя без ошибки UNIQUE"""
    try:
        conn = sqlite3.connect('events_bot.db', check_same_thread=False)
        cursor = conn.cursor()
        
        # Сначала проверяем, существует ли пользователь
        cursor.execute('SELECT 1 FROM users WHERE user_id = ?', (user_id,))
        user_exists = cursor.fetchone()
        
        if user_exists:
            # Обновляем существующего пользователя
            cursor.execute('''
                UPDATE users 
                SET username = ?, first_name = ?, step = ?, updated_at = ?
                WHERE user_id = ?
            ''', (username, first_name, step, datetime.now(), user_id))
            logger.info(f"🔄 Пользователь {user_id} обновлен")
        else:
            # Создаем нового пользователя
            cursor.execute('''
                INSERT INTO users (user_id, username, first_name, step)
                VALUES (?, ?, ?, ?)
            ''', (user_id, username, first_name, step))
            logger.info(f"👤 Новый пользователь {user_id} создан")
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка создания/обновления пользователя: {e}")
        return False

def update_user_step(user_id, step):
    """Обновить только шаг пользователя"""
    try:
        conn = sqlite3.connect('events_bot.db', check_same_thread=False)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE users 
            SET step = ?, updated_at = ?
            WHERE user_id = ?
        ''', (step, datetime.now(), user_id))
        
        conn.commit()
        conn.close()
        logger.info(f"🔄 Шаг пользователя {user_id} обновлен: {step}")
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка обновления шага: {e}")
        return False

def save_application(user_id, event_info):
    """Сохранить заявку"""
    try:
        conn = sqlite3.connect('events_bot.db', check_same_thread=False)
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO applications (user_id, event_info) VALUES (?, ?)',
            (user_id, event_info)
        )
        conn.commit()
        conn.close()
        logger.info(f"✅ Заявка сохранена для пользователя {user_id}")
        return True
    except Exception as e:
        logger.error(f"❌ Ошибка сохранения заявки: {e}")
        return False

# Инициализируем БД
init_database()

# ========== ОБРАБОТЧИКИ ==========

@bot.message_handler(commands=['start'])
def handle_start(message):
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    
    logger.info(f"👤 Пользователь {user_id} запустил бота")
    
    # Создаем или обновляем пользователя
    if create_or_update_user(user_id, username, first_name, 'awaiting_info'):
        welcome_text = (
            f"🎉 Здравствуйте, {first_name}!\n\n"
            "Спасибо, что обратились в Event Agency 'CONCEPT'. Чтобы наши менеджеры смогли дать наиболее точный ответ, поделитесь, пожалуйста, следующей информацией:\n\n"
            "• Тип события (день рождения, свадьба и т.д.)\n"
            "• Дата проведения мероприятия\n"
            "• Место проведения\n"
            "• Примерное количество гостей\n"
            "• Контактный номер телефона\n\n"
            "Ждем ваших ответов! 🎊\n"
            "Свяжемся с Вами в ближайшее время!"
        )
        
        bot.send_message(message.chat.id, welcome_text)
        logger.info(f"✅ Приветствие отправлено пользователю {user_id}")
    else:
        bot.send_message(
            message.chat.id,
            "⚠️ Произошла ошибка при обработке запроса. Пожалуйста, попробуйте еще раз."
        )

@bot.message_handler(commands=['help'])
def handle_help(message):
    help_text = (
        "📋 Доступные команды:\n"
        "/start - начать общение с ботом\n"
        "/help - показать эту справку\n\n"
        "После команды /start просто отправьте информацию о вашем мероприятии!"
    )
    bot.send_message(message.chat.id, help_text)

@bot.message_handler(commands=['status'])
def handle_status(message):
    """Проверка статуса пользователя"""
    user_id = message.from_user.id
    step = get_user_step(user_id)
    
    if step == 'info_received':
        status_text = "✅ Вы уже предоставили информацию. Наш менеджер свяжется с вами!"
    elif step == 'awaiting_info':
        status_text = "⏳ Мы ждем информацию о вашем мероприятии."
    else:
        status_text = "💡 Используйте /start чтобы начать."
    
    bot.send_message(message.chat.id, status_text)

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    user_id = message.from_user.id
    user_text = message.text if message.text else ""
    
    # Пропускаем команды
    if user_text.startswith('/'):
        return
    
    logger.info(f"📩 Сообщение от {user_id}: '{user_text}'")
    
    current_step = get_user_step(user_id)
    logger.info(f"🔍 Шаг пользователя {user_id}: {current_step}")
    
    if current_step == 'awaiting_info':
        # Сохраняем информацию о мероприятии
        if save_application(user_id, user_text):
            # Обновляем шаг пользователя
            if update_user_step(user_id, 'info_received'):
                gratitude_text = (
                    "✅ Спасибо за предоставленную информацию!\n\n"
                    "В ближайшее время к работе с Вами подключится наш менеджер. "
                    "Мы ценим сотрудничество с Вами и готовы ответить на любые вопросы."
                )
                bot.send_message(message.chat.id, gratitude_text)
                logger.info(f"✅ Благодарность отправлена пользователю {user_id}")
            else:
                bot.send_message(
                    message.chat.id,
                    "⚠️ Произошла ошибка при обработке информации."
                )
        else:
            bot.send_message(
                message.chat.id,
                "⚠️ Произошла ошибка при сохранении информации."
            )
    else:
        # Если пользователь не начал с /start
        response_text = (
            f"🔊 Вы написали: '{user_text}'\n\n"
            "💡 Для оформления заявки на мероприятие используйте команду /start"
        )
        bot.send_message(message.chat.id, response_text)

def run_bot():
    """Запуск бота с обработкой ошибок"""
    logger.info("🚀 Запуск Telegram бота...")
    
    while True:
        try:
            bot.polling(
                none_stop=True,
                timeout=60,
                long_polling_timeout=60,
                interval=0
            )
        except Exception as e:
            logger.error(f"❌ Ошибка бота: {e}")
            logger.info("🔄 Перезапуск через 10 секунд...")
            time.sleep(10)

if __name__ == '__main__':
    # Запускаем бот
    run_bot()