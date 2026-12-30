import asyncio
import base64
import json
import os
from urllib.parse import urlencode

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "SIZNING_BOT_TOKEN")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://arenoxyt-ship-it.github.io/Lov-MESSAGE/")
BOT_USERNAME = os.getenv("BOT_USERNAME", "sizning_bot_username")  # @ siz

REQUIRED_CHANNEL_URL = "https://t.me/uououjh"
REQUIRED_CHANNEL = "@uououjh"  # Private kanal bo'lsa -100... ID yozing


class CardForm(StatesGroup):
    waiting_name = State()
    waiting_sub = State()


def encode_start_param(name: str, sub: str) -> str:
    raw = json.dumps({"n": name, "s": sub}, ensure_ascii=False).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def sub_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📢 Kanalga obuna bo‘lish", url=REQUIRED_CHANNEL_URL)],
            [InlineKeyboardButton(text="✅ Obunani tekshirish", callback_data="check_sub")],
        ]
    )


async def is_subscribed(bot: Bot, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=REQUIRED_CHANNEL, user_id=user_id)
        return member.status in {"creator", "administrator", "member", "restricted"}
    except Exception:
        return False


dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message, bot: Bot, state: FSMContext):
    await state.clear()

    if not await is_subscribed(bot, message.from_user.id):
        await message.answer(
            "Botdan foydalanish uchun avval kanalga obuna bo‘ling:",
            reply_markup=sub_keyboard(),
        )
        return

    await message.answer(
        "Salom! Kimga izhor / tabrik tayyorlaymiz?\n"
        "Ismni yuboring (masalan: <b>Obidam</b>):",
        parse_mode="HTML",
    )
    await state.set_state(CardForm.waiting_name)


@dp.callback_query(F.data == "check_sub")
async def check_sub_cb(callback: CallbackQuery, bot: Bot, state: FSMContext):
    if not await is_subscribed(bot, callback.from_user.id):
        await callback.answer("Hali obuna bo‘lmagansiz!", show_alert=True)
        return

    await callback.answer("Obuna tasdiqlandi ✅")
    await callback.message.edit_text(
        "Rahmat! Endi kimga izhor / tabrik tayyorlaymiz?\n"
        "Ismni yuboring (masalan: <b>Obidam</b>):",
        parse_mode="HTML",
    )
    await state.set_state(CardForm.waiting_name)


@dp.message(CardForm.waiting_name, F.text)
async def get_name(message: Message, bot: Bot, state: FSMContext):
    if not await is_subscribed(bot, message.from_user.id):
        await message.answer("Avval kanalga obuna bo‘ling:", reply_markup=sub_keyboard())
        return

    await state.update_data(name=message.text.strip()[:40])
    await message.answer(
        "Endi qisqa kirish matnini yuboring\n"
        "(masalan: <i>senga bir gapim bor</i>):",
        parse_mode="HTML",
    )
    await state.set_state(CardForm.waiting_sub)


@dp.message(CardForm.waiting_sub, F.text)
async def get_sub(message: Message, bot: Bot, state: FSMContext):
    if not await is_subscribed(bot, message.from_user.id):
        await message.answer("Avval kanalga obuna bo‘ling:", reply_markup=sub_keyboard())
        return

    data = await state.get_data()
    name = data["name"]
    sub = message.text.strip()[:80]
    await state.clear()

    base = WEBAPP_URL.rstrip("/") + "/"
    query = urlencode({"name": name, "sub": sub})
    direct_url = f"{base}?{query}"

    token = encode_start_param(name, sub)
    share_link = f"https://t.me/{BOT_USERNAME}?startapp={token}"

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💌 Mini App’da ochish",
                    web_app=WebAppInfo(url=direct_url),
                )
            ]
        ]
    )

    await message.answer(
        f"Tayyor! <b>{name}</b> uchun kartochka yaratildi.\n\n"
        f"Ulashish havolasi:\n<code>{share_link}</code>",
        parse_mode="HTML",
        reply_markup=kb,
    )


async def main():
    bot = Bot(token=BOT_TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())