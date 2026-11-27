import asyncio
import logging
from os import getenv

import discord
from dotenv import load_dotenv
from telegram.ext import Application

from src.discordBot import load_discord_logic
from src.messages import missing_env_vars
from src.telegramBot import load_telegram_logic


REQUIRED_ENV_VARS = (
    "DISCORD_BOT_TOKEN",
    "TELEGRAM_BOT_TOKEN",
    "TELEGRAM_CHAT_ID",
    "DISCORD_CHANNEL_ID",
)


def verify_env():
    """Check that all required environment variables are present."""
    missing_variables = [
        variable for variable in REQUIRED_ENV_VARS if not getenv(variable)
    ]

    if not missing_variables:
        return True

    print(missing_env_vars)
    for variable in missing_variables:
        print(f" - {variable}")
    return False


async def run_services(discord_bot, telegram_application, discord_token):
    """Run both clients on one asyncio loop and shut them down cleanly."""
    updater = telegram_application.updater
    if updater is None:
        raise RuntimeError("The Telegram application must have an updater enabled.")

    initialized = False
    polling_started = False
    application_started = False

    try:
        await telegram_application.initialize()
        initialized = True

        await updater.start_polling()
        polling_started = True

        await telegram_application.start()
        application_started = True

        await discord_bot.start(discord_token)
    finally:
        try:
            if polling_started:
                await updater.stop()
        finally:
            try:
                if application_started:
                    await telegram_application.stop()
            finally:
                try:
                    if initialized:
                        await telegram_application.shutdown()
                finally:
                    await discord_bot.close()


def main():
    load_dotenv()
    if not verify_env():
        raise SystemExit(1)

    discord_token = getenv("DISCORD_BOT_TOKEN")
    telegram_token = getenv("TELEGRAM_BOT_TOKEN")

    intents = discord.Intents.default()
    intents.message_content = True
    discord_bot = discord.Client(intents=intents)
    telegram_application = (
        Application.builder().token(telegram_token).build()
    )

    load_discord_logic(discord_bot, telegram_application.bot)
    load_telegram_logic(telegram_application, discord_bot)

    try:
        asyncio.run(
            run_services(discord_bot, telegram_application, discord_token)
        )
    except KeyboardInterrupt:
        print("--- CTRL + C Detected ---")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
