"""Telegram handlers and helpers for the Discord/Telegram bridge."""

from functools import partial
from io import BytesIO
from os import getenv

from discord import File
from telegram.constants import ParseMode
from telegram.ext import CommandHandler, MessageHandler, filters

from src.terminal_logger import tprint
import src.messages as m


def get_telegram_author_name(user):
    """Prefer a Telegram username, then a person's name, with a safe fallback."""
    if isinstance(user, dict):
        username = user.get("username")
        first_name = user.get("first_name")
        last_name = user.get("last_name")
    else:
        username = getattr(user, "username", None)
        first_name = getattr(user, "first_name", None)
        last_name = getattr(user, "last_name", None)

    if username:
        return username

    full_name = " ".join(name for name in (first_name, last_name) if name)
    return full_name or "Unknown user"


def is_allowed_telegram_chat(update):
    """Return whether an update came from the configured Telegram chat."""
    chat = getattr(update, "effective_chat", None)
    configured_chat_id = getenv("TELEGRAM_CHAT_ID")

    if chat is None or configured_chat_id is None:
        return False

    try:
        return int(chat.id) == int(configured_chat_id)
    except (AttributeError, TypeError, ValueError):
        return False


async def build_and_send_discord_message(message, discord_bot):
    """Send a Telegram text message to the configured Discord channel."""
    channel_id = int(getenv("DISCORD_CHANNEL_ID"))
    channel = discord_bot.get_channel(channel_id)
    if channel:
        author = get_telegram_author_name(message.from_user)
        await channel.send(f"{author}: {message.text}")


async def send_discord_image(author, caption, image, discord_bot):
    """Send a Telegram photo to Discord."""
    channel = discord_bot.get_channel(int(getenv("DISCORD_CHANNEL_ID")))
    if channel:
        await channel.send(
            f"{author}: {caption or ''}",
            file=File(image, "image_from_telegram.png"),
        )


async def send_discord_sticker(author, image, discord_bot):
    """Send a Telegram sticker to Discord as an image file."""
    channel = discord_bot.get_channel(int(getenv("DISCORD_CHANNEL_ID")))
    if channel:
        await channel.send(
            f"{author} {m.sending_sticker}:",
            file=File(image, "image_from_telegram.png"),
        )


async def send_discord_video(author, caption, video, discord_bot):
    """Send a Telegram video to Discord."""
    channel = discord_bot.get_channel(int(getenv("DISCORD_CHANNEL_ID")))
    if channel:
        await channel.send(
            f"{author}: {caption or ''}",
            file=File(video, "video_from_telegram.mp4"),
        )


async def send_discord_audio(author, audio, discord_bot):
    """Send a Telegram voice message to Discord."""
    channel = discord_bot.get_channel(int(getenv("DISCORD_CHANNEL_ID")))
    if channel:
        await channel.send(
            f"{author}:",
            file=File(audio, "voice_message.ogg"),
        )


async def download_telegram_file(context, file_id):
    """Download a Telegram file into memory using the async PTB API."""
    telegram_file = await context.bot.get_file(file_id)
    return BytesIO(await telegram_file.download_as_bytearray())


async def cmd_help(update, context):
    """Reply to the /help command."""
    if update.effective_message:
        await update.effective_message.reply_text(
            text=m.help_cmd_telegram,
            parse_mode=ParseMode.MARKDOWN_V2,
        )


async def non_cmd_error(update, context):
    """Log Telegram callback errors without assuming their values are strings."""
    message = getattr(update, "effective_message", None)
    error = getattr(context, "error", None)
    tprint(f"Update {message!r} caused error: {error!r}")


async def read_and_resend_message(update, context, discord_bot):
    if not is_allowed_telegram_chat(update):
        return

    message = update.effective_message
    author_name = get_telegram_author_name(message.from_user)
    tprint(f"{author_name}: {message.text}")
    await build_and_send_discord_message(message, discord_bot)


async def read_and_resend_photo(update, context, discord_bot):
    if not is_allowed_telegram_chat(update):
        return

    message = update.effective_message
    photo = message.photo[-1]
    image = await download_telegram_file(context, photo.file_id)
    author_name = get_telegram_author_name(message.from_user)
    caption = message.caption

    if caption:
        tprint(
            f"{author_name} {m.sending_image_1} (ID:{photo.file_id}) "
            f"{m.sending_image_2} {caption}"
        )
    else:
        tprint(f"{author_name} {m.sending_image_1} (ID:{photo.file_id})")

    await send_discord_image(author_name, caption, image, discord_bot)


async def read_and_resend_sticker(update, context, discord_bot):
    if not is_allowed_telegram_chat(update):
        return

    message = update.effective_message
    sticker = message.sticker
    image = await download_telegram_file(context, sticker.file_id)
    author_name = get_telegram_author_name(message.from_user)

    tprint(f"{author_name} {m.sending_sticker} (ID:{sticker.file_id})")
    await send_discord_sticker(author_name, image, discord_bot)


async def read_and_resend_video(update, context, discord_bot):
    if not is_allowed_telegram_chat(update):
        return

    message = update.effective_message
    video = message.video
    video_file = await download_telegram_file(context, video.file_id)
    author_name = get_telegram_author_name(message.from_user)
    caption = message.caption

    if caption:
        tprint(
            f"{author_name} {m.sending_video_1} (ID:{video.file_id}) "
            f"{m.sending_video_2} {caption}"
        )
    else:
        tprint(f"{author_name} {m.sending_video_1} (ID:{video.file_id})")

    await send_discord_video(author_name, caption, video_file, discord_bot)


async def read_and_resend_audio(update, context, discord_bot):
    if not is_allowed_telegram_chat(update):
        return

    message = update.effective_message
    voice = message.voice
    audio = await download_telegram_file(context, voice.file_id)
    author_name = get_telegram_author_name(message.from_user)

    tprint(f"{author_name} {m.sending_voice} (ID:{voice.file_id})")
    await send_discord_audio(author_name, audio, discord_bot)


def load_telegram_logic(application, discord_bot):
    """Register Telegram handlers on the PTB Application."""
    tprint(m.loading_logic)

    application.add_handler(CommandHandler("help", cmd_help))
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            partial(read_and_resend_message, discord_bot=discord_bot),
        )
    )
    application.add_handler(
        MessageHandler(
            filters.PHOTO,
            partial(read_and_resend_photo, discord_bot=discord_bot),
        )
    )
    application.add_handler(
        MessageHandler(
            filters.Sticker.ALL,
            partial(read_and_resend_sticker, discord_bot=discord_bot),
        )
    )
    application.add_handler(
        MessageHandler(
            filters.VIDEO,
            partial(read_and_resend_video, discord_bot=discord_bot),
        )
    )
    application.add_handler(
        MessageHandler(
            filters.VOICE,
            partial(read_and_resend_audio, discord_bot=discord_bot),
        )
    )
    application.add_error_handler(non_cmd_error)
