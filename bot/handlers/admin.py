"""
Служебные команды только для администратора (ADMIN_CHAT_ID).
5.3: смена аватара бота по фото.
"""
import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.types import InputProfilePhotoStatic

from config import get_settings

logger = logging.getLogger(__name__)

router = Router(name="admin")


def _is_admin(user_id: int) -> bool:
    return user_id == get_settings().ADMIN_CHAT_ID


@router.message(Command("set_avatar"), F.reply_to_message.photo)
async def cmd_set_avatar_reply(message: Message) -> None:
    """Смена аватара бота: админ отвечает командой /set_avatar на фото."""
    if not _is_admin(message.from_user.id):
        return
    photo = message.reply_to_message.photo[-1]
    try:
        await message.bot.set_my_profile_photo(
            photo=InputProfilePhotoStatic(photo=photo.file_id)
        )
        await message.reply("✅ Аватар бота обновлён.")
    except Exception as e:
        logger.warning("set_my_profile_photo failed: %s", e)
        await message.reply(
            "Не удалось установить фото. Убедитесь, что отправлено новое фото (JPG). "
            "Или смените аватар вручную: @BotFather → бот → Edit Bot → Edit Botpic."
        )


@router.message(Command("set_avatar"))
async def cmd_set_avatar_no_reply(message: Message) -> None:
    """Подсказка: ответьте на фото командой /set_avatar."""
    if not _is_admin(message.from_user.id):
        return
    await message.reply(
        "Отправьте фото в чат и ответьте на него командой /set_avatar, "
        "чтобы установить его как аватар бота."
    )


@router.message(F.photo, F.caption == "/set_avatar")
async def set_avatar_from_caption(message: Message) -> None:
    """Смена аватара: админ отправляет фото с подписью /set_avatar."""
    if not _is_admin(message.from_user.id):
        return
    photo = message.photo[-1]
    try:
        await message.bot.set_my_profile_photo(
            photo=InputProfilePhotoStatic(photo=photo.file_id)
        )
        await message.reply("✅ Аватар бота обновлён.")
    except Exception as e:
        logger.warning("set_my_profile_photo failed: %s", e)
        await message.reply(
            "Не удалось установить фото. Попробуйте ответить на фото командой /set_avatar "
            "или смените аватар вручную через @BotFather."
        )
