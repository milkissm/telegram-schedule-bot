"""Проверка прав администратора по списку Telegram ID."""

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from src.utils.config import get_admin_ids

ACCESS_DENIED_MESSAGE = "Доступ запрещён. Команда доступна только администратору"
ACCESS_DENIED_CALLBACK = "Доступ запрещён"


class AdminMiddleware(BaseMiddleware):
    """Пропускает к административным обработчикам только пользователей из ADMIN_IDS."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None:
            return None

        if user.id in get_admin_ids():
            return await handler(event, data)

        if isinstance(event, Message):
            await event.answer(ACCESS_DENIED_MESSAGE)
        elif isinstance(event, CallbackQuery):
            await event.answer(ACCESS_DENIED_CALLBACK, show_alert=True)

        return None
