import asyncio
import logging
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from app.bot.handlers import router
from app.database.models import create_db, drop_db
import uvicorn
from app.web.main import app as web_app

load_dotenv()

bot = Bot(token=os.getenv("BOT_TOKEN"))
dp = Dispatcher()

async def run_web_server():
    """Запуск веб-сервера Uvicorn"""
    config = uvicorn.Config(
        web_app,
        host="0.0.0.0",
        port=8080,
        log_level=logging.INFO
    )
    server = uvicorn.Server(config)
    await server.serve()

async def run_bot():
    """Запуск телеграм-бота"""
    dp.include_router(router)
    await dp.start_polling(bot)

async def main():
    """Основная асинхронная функция"""
    await create_db()  # Инициализация БД
    
    # Создаем и запускаем задачи параллельно
    web_task = asyncio.create_task(run_web_server())
    bot_task = asyncio.create_task(run_bot())
    
    # Ожидаем завершения обеих задач
    await asyncio.gather(web_task, bot_task)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Приложение остановлено")
    except Exception as e:
        logging.error(f"Критическая ошибка: {e}")
    finally:
        # Дополнительные действия при завершении
        logging.info("Приложение завершено")