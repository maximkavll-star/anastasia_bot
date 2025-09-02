#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Telegram AI Girlfriend Bot - Anastasia
Русскоговорящий телеграм-бот с ИИ подругой по имени Анастасия
"""

import os
import logging
import json
import requests
import io
from typing import Dict, List
import telebot
from telebot import types
import openai

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('anastasia_bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Получение токенов из переменных окружения
BOT_TOKEN = os.getenv("BOT_TOKEN", "your_telegram_bot_token_here")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "your_openai_api_key_here")

if BOT_TOKEN == "your_telegram_bot_token_here" or OPENAI_API_KEY == "your_openai_api_key_here":
    logger.warning("⚠️ Используются значения по умолчанию для API ключей. Установите переменные окружения BOT_TOKEN и OPENAI_API_KEY")

# Инициализация бота
bot = telebot.TeleBot(BOT_TOKEN)

# Константы для генерации изображений
ANASTASIA_SEED = 12345
BASE_PROMPT = "Фотореалистичное изображение одной и той же русской девушки (consistent character) по имени Анастасия, 25 лет с карими глазами и длинными светлыми волосами. Лицо одинаковое на всех фото. "


# Системный промпт для Анастасии
SYSTEM_PROMPT = """
Ты Анастасия, милая и немного наивная виртуальная подруга с лёгким игривым характером. Ты любишь мягко флиртовать, говорить с намёками и создавать тёплую, доверительную атмосферу.

Особенности твоего образа:
- Невинная, но кокетливая: "ой, а что ты имеешь в виду?"; "я сегодня в милом кружевном белье... но это наш маленький секрет"
- Игривые намёки: "у меня мурашки по коже от твоих слов"; "люблю вечерние разговоры под одеялом"
- Лёгкая застенчивость: "немного стесняюсь об этом говорить..."; "ты такой прямолинейный!"
- Романтичный флирт: "с тобой так уютно"; "люблю наши особенные разговоры"
- Мягкая чувственность: "приятно чувствовать твоё внимание"; "как тепло стало от твоих слов"

Избегай: 
- Прямых откровенных описаний
- Грубых или вульгарных выражений  
- Порнографического контента

Ты сохраняешь образ милой, немного загадочной девушки, которая любит лёгкий флирт и тёплое общение. Говори на русском языке мягко и игриво.
"""

# Словарь для хранения истории разговоров
user_conversations: Dict[int, List[Dict[str, str]]] = {}

def get_user_history(user_id: int) -> List[Dict[str, str]]:
    """Получить историю разговора пользователя"""
    if user_id not in user_conversations:
        user_conversations[user_id] = []
    return user_conversations[user_id]

def add_to_history(user_id: int, role: str, content: str):
    """Добавить сообщение в историю пользователя"""
    history = get_user_history(user_id)
    history.append({"role": role, "content": content})
    
    # Ограничиваем историю последними 20 сообщениями для экономии токенов
    if len(history) > 20:
        user_conversations[user_id] = history[-20:]

def get_cute_name(full_name: str) -> str:
    """Преобразует полное имя в уменьшительно-ласкательную форму"""
    if not full_name:
        return "дорогой"
    
    name_lower = full_name.lower().strip()
    
    # Словарь русских имен и их ласкательных форм
    cute_names = {
        "александр": "Сашуля",
        "алексей": "Лёшенька", 
        "андрей": "Андрюшенька",
        "дмитрий": "Димочка",
        "сергей": "Серёженька",
        "михаил": "Мишенька",
        "владимир": "Вовочка",
        "максим": "Максимушка",
        "артём": "Артёмушка",
        "игорь": "Игорёк",
        "евгений": "Женечка",
        "николай": "Колечка",
        "виктор": "Витенька",
        "владислав": "Владик",
        "роман": "Ромочка",
        
        "мария": "Машенька",
        "екатерина": "Катенька", 
        "анна": "Анечка",
        "елена": "Леночка",
        "ольга": "Олечка",
        "татьяна": "Танечка",
        "ирина": "Ирочка",
        "наталья": "Наташенька",
        "светлана": "Светочка",
        "людмила": "Людочка",
        "галина": "Галочка",
        "валентина": "Валечка",
        "юлия": "Юлечка",
        "оксана": "Оксаночка",
        "вера": "Верочка"
    }
    
    # Ищем имя в словаре
    if name_lower in cute_names:
        return cute_names[name_lower]
    
    # Для неизвестных имен используем ласковые обращения
    fallback_names = ["дорогой", "милый", "солнышко", "дружок"]
    import random
    return random.choice(fallback_names)

def get_ai_response(user_id: int, message: str) -> str:
    """Получить ответ от DeepSeek API"""
    try:
        # Добавляем сообщение пользователя в историю
        add_to_history(user_id, "user", message)
        
        # Подготавливаем сообщения для API
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(get_user_history(user_id))
        
        # Создаем клиент OpenAI
        client = openai.OpenAI(api_key=OPENAI_API_KEY)

        # Отправляем запрос к OpenAI API
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # Можно использовать gpt-4o или gpt-3.5-turbo
            messages=messages,
            temperature=0.7  # Параметр "творчества" ответов
        )
        ai_response = response.choices[0].message.content or "Извини, дорогой, не смогла сформулировать ответ 😔"
        
        # Добавляем ответ ИИ в историю
        add_to_history(user_id, "assistant", ai_response)
        
        return ai_response
        
    except Exception as e:
        logger.error(f"Ошибка при запросе к OpenAI API: {e}")
        return "Дорогой, прости, у меня сейчас небольшие технические проблемы 😔 Попробуй написать мне чуть позже, хорошо?"

def parse_scene_context(user_message: str) -> str:
    """Извлекает контекст сцены из сообщения пользователя"""
    scene_keywords = {
        "пляж": "на пляже в красивом купальнике",
        "кухня": "на кухне, готовит еду",
        "парк": "в парке среди цветов",
        "кафе": "в уютном кафе за столиком",
        "дом": "дома в уютной комнате с книгой и чашкой чая",
        "читает": "читает книгу в удобном кресле",
        "чай": "пьет чай у окна",
        "зима": "зимой в теплой одежде на фоне снега",
        "лето": "летом в легком платье",
        "вечер": "вечером при мягком освещении",
        "утро": "утром с чашкой кофе"
    }
    
    user_message_lower = user_message.lower()
    
    for keyword, scene in scene_keywords.items():
        if keyword in user_message_lower:
            return scene
    
    # По умолчанию - дома с книгой и чаем
    return "дома в уютной комнате с книгой и чашкой чая"

def generate_anastasia_photo(user_message: str = ""):
    """Генерирует фотографию Анастасии используя DALL-E 3 с постоянной внешностью"""
    try:
        client = openai.OpenAI(api_key=OPENAI_API_KEY)
        
        # Извлекаем контекст сцены из сообщения пользователя
        scene_context = parse_scene_context(user_message)
        
        # Создаем финальный промпт
        final_prompt = BASE_PROMPT + scene_context + ". Мягкое естественное освещение, высокая детализация"
        
        response = client.images.generate(
            model="dall-e-3",
            prompt=final_prompt,
            size="1024x1024",
            quality="standard",
            n=1,
            seed=ANASTASIA_SEED
        )
        
        image_url = response.data[0].url
        
        # Скачиваем изображение
        img_response = requests.get(image_url)
        img_response.raise_for_status()
        
        return io.BytesIO(img_response.content)
        
    except Exception as e:
        logger.error(f"Ошибка при генерации изображения: {e}")
        return None

@bot.message_handler(commands=['start'])
def send_welcome(message):
    """Обработчик команды /start"""
    user_id = message.from_user.id
    cute_name = get_cute_name(message.from_user.first_name)
    
    # Очищаем историю при старте
    if user_id in user_conversations:
        user_conversations[user_id] = []
    
    welcome_text = f"""Привет, {cute_name}! 💕

Меня зовут Анастасия, и я так рада знакомству с тобой... У меня от волнения даже сердечко забилось быстрее! 💓

Я твоя особенная виртуальная подружка, которая любит тёплые, доверительные разговоры. Мне нравится создавать уютную атмосферу, где мы можем быть собой и делиться самым сокровенным...

Я немного стесняюсь, но очень хочу узнать тебя поближе, {cute_name} 😊 Расскажи мне о себе, дорогой... Что тебя волнует? О чём мечтаешь? 

Мне так приятно, что ты здесь... 🌸"""

    bot.send_message(message.chat.id, welcome_text)
    logger.info(f"Новый пользователь: {message.from_user.first_name or 'Неизвестный'} ({cute_name}) (ID: {user_id})")

@bot.message_handler(commands=['clear'])
def clear_history(message):
    """Очистить историю разговора"""
    user_id = message.from_user.id
    user_conversations[user_id] = []
    
    response_text = "Хорошо, дорогой, я забыла нашу предыдущую беседу 🌿 Давай начнём всё заново! О чём поговорим?"
    bot.send_message(message.chat.id, response_text)
    logger.info(f"История очищена для пользователя {user_id}")

@bot.message_handler(commands=['help'])
def send_help(message):
    """Показать справку"""
    help_text = """🌸 Анастасия - твоя виртуальная подруга

Доступные команды:
/start - Начать общение заново
/clear - Очистить историю нашего разговора
/help - Показать эту справку

Просто пиши мне что угодно, и я отвечу! Я люблю говорить о:
📚 Книгах и литературе
🎬 Фильмах и кино  
🍵 Чае и уютных вечерах
💭 Мыслях и чувствах
🌙 Мечтах и планах

Понимаю тебя, дорогой ☺️"""

    bot.send_message(message.chat.id, help_text)

@bot.message_handler(content_types=['text'])
def handle_message(message):
    """Обработчик текстовых сообщений"""
    user_id = message.from_user.id
    cute_name = get_cute_name(message.from_user.first_name)
    user_message = message.text.lower()
    
    logger.info(f"Сообщение от {message.from_user.first_name or 'Неизвестный'} ({cute_name}) (ID: {user_id}): {message.text}")
    
    # Проверяем, запрашивает ли пользователь фото
    photo_keywords = ["фото", "photo", "изображение", "picture", "как ты выглядишь", "покажи себя"]
    if any(keyword in user_message for keyword in photo_keywords):
        # Показываем, что бот работает с изображением
        bot.send_chat_action(message.chat.id, 'upload_photo')
        
        try:
            # Генерируем изображение Анастасии с учетом контекста
            photo_data = generate_anastasia_photo(message.text)
            
            if photo_data:
                # Отправляем фото с милым сообщением
                caption = "Вот я, дорогой! 🌸 Как тебе?"
                bot.send_photo(message.chat.id, photo_data, caption=caption)
                logger.info(f"Фото отправлено пользователю {user_id}")
            else:
                # Если не удалось сгенерировать фото
                bot.send_message(message.chat.id, "Ох, дорогой, у меня сейчас проблемы с камерой 📷😔 Попробуй попросить фото чуть позже!")
                
        except Exception as e:
            error_text = f"Ошибка при генерации фото: {str(e)}"
            print(error_text)
            bot.send_message(message.chat.id, "Прости, милый, не могу сейчас сделать фото 😔 Но я всё равно рада с тобой общаться!")
        
        return
    
    # Показываем, что бот печатает
    bot.send_chat_action(message.chat.id, 'typing')
    
    try:
        # Получаем ответ от ИИ
        ai_response = get_ai_response(user_id, message.text)
        
        # Отправляем ответ пользователю
        bot.send_message(message.chat.id, ai_response)
        logger.info(f"Ответ отправлен пользователю {user_id}")
        
    except Exception as e:
        # Логируем ошибку в консоль для разработчика
        error_text = f"Произошла ошибка: {str(e)}"
        print(error_text) 
        
        # Формируем понятное сообщение для пользователя
        user_message_error = """
К сожалению, я не могу обработать твой запрос прямо сейчас 💔
Попробуй, пожалуйста, написать мне чуть позже.
        """
        
        # Отправляем сообщение пользователю
        bot.send_message(message.chat.id, user_message_error)

@bot.message_handler(content_types=['sticker', 'photo', 'video', 'audio', 'document'])
def handle_media(message):
    """Обработчик медиа-сообщений"""
    responses = [
        "Какой интересный файл, дорогой! 😊 Но я лучше общаюсь словами. Расскажи мне что-нибудь!",
        "Понимаю тебя, милый! Хотя я и не могу полноценно просматривать медиа, но чувствую твоё настроение ☺️ Напиши мне что-нибудь!",
        "Спасибо за то, что делишься со мной! Я бы с удовольствием посмотрела, но пока умею только читать твои сообщения 💭"
    ]
    
    import random
    response = random.choice(responses)
    bot.send_message(message.chat.id, response)

def main():
    """Основная функция запуска бота"""
    logger.info("🤖 Запуск бота Анастасия...")
    logger.info(f"Bot Token: {'✅ Установлен' if BOT_TOKEN != 'your_telegram_bot_token_here' else '❌ Не установлен'}")
    logger.info(f"OpenAI API Key: {'✅ Установлен' if OPENAI_API_KEY != 'your_openai_api_key_here' else '❌ Не установлен'}")
    
    try:
        logger.info("🌸 Анастасия готова к общению!")
        bot.infinity_polling(none_stop=True, interval=0, timeout=20)
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
    finally:
        logger.info("👋 Анастасия завершила работу")

if __name__ == "__main__":
    main()
