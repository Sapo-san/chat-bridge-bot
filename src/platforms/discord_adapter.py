"""Discord client events and registration."""

import discord
from telegram import Bot

from src.bridge import (
    discord_author_name,
    format_discord_attachment,
    forward_discord_message,
)
from src.config import Settings
from src.messages import loading_logic
from src.terminal_logger import dprint


def register_discord_handlers(
    client: discord.Client,
    telegram_bot: Bot,
    settings: Settings,
) -> discord.Client:
    """Attach the bridge callbacks to a Discord client."""
    dprint(loading_logic)

    @client.event
    async def on_ready() -> None:
        dprint(f"Sesión iniciada correctamente en discord como {client.user}")

    @client.event
    async def on_message(message: discord.Message) -> None:
        if message.author == client.user:
            return

        if message.channel.id != settings.discord_channel_id:
            return

        author = discord_author_name(message.author)
        if message.attachments:
            for attachment in message.attachments:
                dprint(format_discord_attachment(author, attachment.url))
        else:
            dprint(f"{author}: {message.content}")

        await forward_discord_message(message, telegram_bot, settings)

    return client
