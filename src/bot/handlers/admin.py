"""Обработчики команд администратора."""

from aiogram import Router

from src.bot.middlewares.check_admin import AdminMiddleware

router = Router(name="admin")
router.message.middleware(AdminMiddleware())
router.callback_query.middleware(AdminMiddleware())
