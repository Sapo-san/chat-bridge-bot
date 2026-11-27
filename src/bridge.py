"""Shared message formatting and cross-platform delivery logic."""

from collections.abc import Mapping
from io import BytesIO
from typing import cast

import discord
import telegram
from discord import File

from src.config import Settings


def discord_author_name(author: discord.User | discord.Member) -> str:
    """Return a usable Discord name when the server nickname is unavailable."""
    return (
        getattr(author, "display_name", None)
        or getattr(author, "nick", None)
        or getattr(author, "name", None)
        or "Unknown user"
    )


def telegram_author_name(
    user: telegram.User | Mapping[str, str | None] | None,
) -> str:
    """Prefer a Telegram username, falling back to the user's full name."""
    if user is None:
        return "Unknown user"

    if isinstance(user, Mapping):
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


def format_discord_text(author: str, text: str) -> str:
    return f"{author}: {text}"


def format_discord_attachment(author: str, url: str) -> str:
    return f"{author}: {url}"


def format_telegram_text(author: str, text: str) -> str:
    return f"{author}: {text}"


def format_telegram_media(
    author: str,
    caption: str | None = None,
    label: str | None = None,
) -> str:
    if label:
        return f"{author} {label}:"
    if caption is None:
        return f"{author}:"
    return f"{author}: {caption or ''}"


async def forward_discord_message(
    message: discord.Message,
    telegram_bot: telegram.Bot,
    settings: Settings,
) -> None:
    """Relay a Discord text message or attachment URLs to Telegram."""
    author = discord_author_name(message.author)
    if message.attachments:
        for attachment in message.attachments:
            await telegram_bot.send_message(
                chat_id=settings.telegram_chat_id,
                text=format_discord_attachment(author, attachment.url),
            )
    else:
        await telegram_bot.send_message(
            chat_id=settings.telegram_chat_id,
            text=format_discord_text(author, message.content),
        )


async def forward_telegram_text(
    message: telegram.Message,
    discord_bot: discord.Client,
    settings: Settings,
) -> None:
    """Relay a Telegram text message to Discord."""
    channel = cast(
        discord.abc.Messageable | None,
        discord_bot.get_channel(settings.discord_channel_id),
    )
    if channel:
        author = telegram_author_name(message.from_user)
        await channel.send(format_telegram_text(author, message.text or ""))


async def forward_telegram_media(
    author: str,
    content: BytesIO,
    filename: str,
    discord_bot: discord.Client,
    settings: Settings,
    *,
    caption: str | None = None,
    label: str | None = None,
) -> None:
    """Relay a downloaded Telegram media file to Discord."""
    channel = cast(
        discord.abc.Messageable | None,
        discord_bot.get_channel(settings.discord_channel_id),
    )
    if channel:
        await channel.send(
            format_telegram_media(author, caption, label),
            file=File(content, filename),
        )
