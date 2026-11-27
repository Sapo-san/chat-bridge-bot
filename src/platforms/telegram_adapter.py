"""Telegram handlers and registration."""

from functools import partial
from io import BytesIO

import discord
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from src.bridge import (
    forward_telegram_media,
    forward_telegram_text,
    telegram_author_name,
)
from src.config import Settings
from src.messages import (
    help_cmd_telegram,
    loading_logic,
    sending_image_1,
    sending_image_2,
    sending_sticker,
    sending_video_1,
    sending_video_2,
    sending_voice,
)
from src.terminal_logger import tprint


def is_allowed_telegram_chat(update: Update, settings: Settings) -> bool:
    """Return whether an update came from the configured Telegram chat."""
    chat = getattr(update, "effective_chat", None)
    return chat is not None and chat.id == settings.telegram_chat_id


async def download_telegram_file(
    context: ContextTypes.DEFAULT_TYPE,
    file_id: str,
) -> BytesIO:
    """Download a Telegram file into memory using the asynchronous API."""
    telegram_file = await context.bot.get_file(file_id)
    return BytesIO(await telegram_file.download_as_bytearray())


async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    """Reply to the /help command."""
    if update.effective_message:
        await update.effective_message.reply_text(
            text=help_cmd_telegram,
            parse_mode=ParseMode.MARKDOWN_V2,
        )


async def error_handler(
    update: object,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    """Log Telegram callback errors without assuming string values."""
    message = getattr(update, "effective_message", None)
    error = getattr(context, "error", None)
    tprint(f"Update {message!r} caused error: {error!r}")


async def text_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    *,
    discord_bot: discord.Client,
    settings: Settings,
) -> None:
    if not is_allowed_telegram_chat(update, settings):
        return

    message = update.effective_message
    if message is None or message.text is None:
        return

    author = telegram_author_name(message.from_user)
    tprint(f"{author}: {message.text}")
    await forward_telegram_text(message, discord_bot, settings)


async def photo_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    *,
    discord_bot: discord.Client,
    settings: Settings,
) -> None:
    if not is_allowed_telegram_chat(update, settings):
        return

    message = update.effective_message
    if message is None or not message.photo:
        return

    photo = message.photo[-1]
    image = await download_telegram_file(context, photo.file_id)
    author = telegram_author_name(message.from_user)

    if message.caption:
        tprint(
            f"{author} {sending_image_1} (ID:{photo.file_id}) "
            f"{sending_image_2} {message.caption}"
        )
    else:
        tprint(f"{author} {sending_image_1} (ID:{photo.file_id})")

    await forward_telegram_media(
        author,
        image,
        "image_from_telegram.png",
        discord_bot,
        settings,
        caption=message.caption,
    )


async def sticker_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    *,
    discord_bot: discord.Client,
    settings: Settings,
) -> None:
    if not is_allowed_telegram_chat(update, settings):
        return

    message = update.effective_message
    if message is None or message.sticker is None:
        return

    sticker = message.sticker
    image = await download_telegram_file(context, sticker.file_id)
    author = telegram_author_name(message.from_user)

    tprint(f"{author} {sending_sticker} (ID:{sticker.file_id})")
    await forward_telegram_media(
        author,
        image,
        "image_from_telegram.png",
        discord_bot,
        settings,
        label=sending_sticker,
    )


async def video_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    *,
    discord_bot: discord.Client,
    settings: Settings,
) -> None:
    if not is_allowed_telegram_chat(update, settings):
        return

    message = update.effective_message
    if message is None or message.video is None:
        return

    video = message.video
    video_file = await download_telegram_file(context, video.file_id)
    author = telegram_author_name(message.from_user)

    if message.caption:
        tprint(
            f"{author} {sending_video_1} (ID:{video.file_id}) "
            f"{sending_video_2} {message.caption}"
        )
    else:
        tprint(f"{author} {sending_video_1} (ID:{video.file_id})")

    await forward_telegram_media(
        author,
        video_file,
        "video_from_telegram.mp4",
        discord_bot,
        settings,
        caption=message.caption,
    )


async def voice_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    *,
    discord_bot: discord.Client,
    settings: Settings,
) -> None:
    if not is_allowed_telegram_chat(update, settings):
        return

    message = update.effective_message
    if message is None or message.voice is None:
        return

    voice = message.voice
    audio = await download_telegram_file(context, voice.file_id)
    author = telegram_author_name(message.from_user)

    tprint(f"{author} {sending_voice} (ID:{voice.file_id})")
    await forward_telegram_media(
        author,
        audio,
        "voice_message.ogg",
        discord_bot,
        settings,
        label="",
    )


def register_telegram_handlers(
    application: Application,
    discord_bot: discord.Client,
    settings: Settings,
) -> Application:
    """Register Telegram update and error handlers on an Application."""
    tprint(loading_logic)

    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            partial(text_handler, discord_bot=discord_bot, settings=settings),
        )
    )
    application.add_handler(
        MessageHandler(
            filters.PHOTO,
            partial(photo_handler, discord_bot=discord_bot, settings=settings),
        )
    )
    application.add_handler(
        MessageHandler(
            filters.Sticker.ALL,
            partial(sticker_handler, discord_bot=discord_bot, settings=settings),
        )
    )
    application.add_handler(
        MessageHandler(
            filters.VIDEO,
            partial(video_handler, discord_bot=discord_bot, settings=settings),
        )
    )
    application.add_handler(
        MessageHandler(
            filters.VOICE,
            partial(voice_handler, discord_bot=discord_bot, settings=settings),
        )
    )
    application.add_error_handler(error_handler)
    return application
