import asyncio
import os
import logging
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import LabeledPrice, PreCheckoutQuery, Message, SuccessfulPayment
import aiohttp

from database import create_db_and_tables
from db_service import (
    get_or_create_user, set_user_model,
    grant_access_db, check_access_db, add_message_db, get_history_by_model
)
from ai_service import get_ai_response

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

BOT_TOKEN = os.getenv("BOT_TOKEN")

LLAMA_MODEL = "meta-llama/llama-3.3-70b-instruct:free"
GPT_MODEL = "openai/gpt-oss-20b:free"
DEFAULT_MODEL = LLAMA_MODEL

PRODUCT_TITLE = "Доступ к ИИ на 1 день"
PRICE_STARS = 1
CURRENCY = "XTR"
INVOICE_PAYLOAD = "ai_subscription_1d"
PRODUCT_DESCRIPTION = f"Неограниченное общение с моделями {LLAMA_MODEL.split('/')[1].split(':')[0]} и {GPT_MODEL.split('/')[1].split(':')[0]}"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
session = None

async def on_startup():
    global session
    await create_db_and_tables()
    session = aiohttp.ClientSession()
    logging.info("Bot started, DB and aiohttp session created.")

async def on_shutdown():
    if session:
        await session.close()
        logging.info("aiohttp session closed. Bot shut down.")

async def switch_model_handler(message: types.Message, model_name: str, model_alias: str):
    user_id = message.from_user.id
    await get_or_create_user(user_id)
    
    await set_user_model(user_id, model_name)
    
    await message.answer(
        f"✅ Модель успешно переключена на **{model_alias}**.\n"
        "Ваша история для этой модели сохранена отдельно."
    )
    logging.info(f"User {user_id} switched model to {model_alias}")

@dp.message(Command("llama"))
async def llama_handler(message: types.Message):
    await switch_model_handler(message, LLAMA_MODEL, "LLaMA 3.3 70B")

@dp.message(Command("gpt"))
async def gpt_handler(message: types.Message):
    await switch_model_handler(message, GPT_MODEL, "GPT-OSS 20B")

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    user_id = message.from_user.id
    user = await get_or_create_user(user_id) 
    
    await message.answer(
        f"Привет, {message.from_user.full_name}! Я бот с ИИ.\n"
        f"Текущая модель: **{user.current_model.split('/')[1].split(':')[0]}**.\n"
        f"Чтобы получить доступ, используйте /buy. Для смены модели: /llama или /gpt."
    )
    logging.info(f"User {user_id} started the bot. Model: {user.current_model}")

@dp.message(Command("buy"))
async def buy_access_handler(message: types.Message):
    user_id = message.from_user.id
    await get_or_create_user(user_id)
    
    if await check_access_db(user_id):
        await message.answer("У вас уже есть активная подписка! Начинайте общение.")
        logging.info(f"User {user_id} tried to buy but already has access.")
        return

    prices = [LabeledPrice(label=PRODUCT_TITLE, amount=PRICE_STARS)]

    try:
        await bot.send_invoice(
            chat_id=user_id,
            title=PRODUCT_TITLE,
            description=PRODUCT_DESCRIPTION,
            payload=INVOICE_PAYLOAD,
            provider_token="",
            currency=CURRENCY,
            prices=prices,
            is_flexible=False
        )
        logging.info(f"Invoice for {PRICE_STARS} XTR sent to user {user_id}.")
    except Exception as e:
        logging.error(f"Failed to send invoice to user {user_id}: {e}")
        await message.answer("Извините, не удалось создать счет. Попробуйте позже.")


@dp.pre_checkout_query(lambda query: query.invoice_payload == INVOICE_PAYLOAD)
async def pre_checkout_query_handler(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)
    logging.info(f"Pre-checkout query answered (OK) for user {pre_checkout_query.from_user.id}.")

@dp.message(F.successful_payment)
async def successful_payment_handler(message: Message):
    user_id = message.from_user.id
    payment: SuccessfulPayment = message.successful_payment
    
    await grant_access_db(user_id)
    
    await message.answer(
        "🎉 Спасибо за покупку! Доступ к ИИ активирован.\nМожете начинать общение или выбрать модель: /llama или /gpt."
    )
    logging.info(f"Payment successful for user {user_id}. Amount: {payment.total_amount} {payment.currency}. Access granted in DB.")

@dp.message(F.text)
async def chat_handler(message: types.Message):
    user_id = message.from_user.id
    user_text = message.text

    user = await get_or_create_user(user_id)
    current_model = user.current_model
    
    if not await check_access_db(user_id):
        await message.answer(f"Для общения с ИИ нужна подписка. Используйте команду /buy для покупки ({PRICE_STARS} {CURRENCY}).")
        logging.warning(f"User {user_id} denied AI access: no subscription.")
        return

    history = await get_history_by_model(user_id, current_model, limit=5)
    
    messages_for_api = history + [{"role": "user", "content": user_text}]
    
    logging.info(f"User {user_id} querying {current_model}: '{user_text[:30]}...'")
    
    ai_resp = await get_ai_response(messages_for_api, current_model, session)
    
    await add_message_db(user_id, current_model, "user", user_text)
    await add_message_db(user_id, current_model, "assistant", ai_resp)
    
    await message.answer(ai_resp)
    logging.info(f"AI response from {current_model} sent to user {user_id}. Length: {len(ai_resp)} chars.")

async def main():
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass