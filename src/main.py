import logging
import asyncio
from aiohttp import web
from aiogram import Bot, Dispatcher, types
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from handlers.admin import admin_router
from handlers.basic import basic_router
from handlers.comunication import comunication_router
from handlers.orders import user_orders_router, admin_orders_router
from handlers.payments import user_payments_router, admin_payments_router
from handlers.statistics import statistics_router
from handlers.users import user_router
from services.database_service import DBCreator
from utils.logging import logger
from config import Config


WEBHOOK_PATH = f"/webhook/{Config.BOT_TOKEN}"
WEBHOOK_URL = f"{Config.WEBHOOK_HOST}{WEBHOOK_PATH}"  # Повинен бути HTTPS


async def on_startup(dp: Dispatcher, bot: Bot):
    await DBCreator.create_tables()
    logger.info("Таблиці БД створені")

    await bot.set_webhook(WEBHOOK_URL)
    logger.info(f"Webhook встановлено за адресою {WEBHOOK_URL}")


async def on_shutdown(dp: Dispatcher, bot: Bot):
    logger.info("Видаляємо webhook")
    await bot.delete_webhook()
    await dp.storage.close()
    await dp.storage.wait_closed()
    await bot.session.close()
    logger.info("Чистка завершена")


async def handle_webhook(request: web.Request):
    bot = request.app['bot']
    dp = request.app['dp']
    data = await request.json()

    update = types.Update.model_validate(data)
    await dp.feed_update(bot, update)
    return web.Response()


async def handle_root(request: web.Request):
    return web.Response(text="Бот працює!")


def register_routers(dp: Dispatcher):
    dp.include_router(admin_router)
    dp.include_router(admin_orders_router)
    dp.include_router(admin_payments_router)
    dp.include_router(statistics_router)
    dp.include_router(comunication_router)
    dp.include_router(basic_router)
    dp.include_router(user_orders_router)
    dp.include_router(user_payments_router)
    dp.include_router(user_router)
    logger.info("Всі роутери зареєстровані")


async def main():
    bot = Bot(token=Config.BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    register_routers(dp)

    app = web.Application()
    app['bot'] = bot
    app['dp'] = dp

    app.router.add_post(WEBHOOK_PATH, handle_webhook)
    app.router.add_get('/', handle_root)

    await on_startup(dp, bot)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=Config.PORT)
    await site.start()

    logger.info("Сервер запущено. Очікування запитів...")

    try:
        while True:
            await asyncio.sleep(3600)
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        await on_shutdown(dp, bot)
        await runner.cleanup()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except Exception as e:
        logger.error(f"Помилка запуску бота: {e}")
