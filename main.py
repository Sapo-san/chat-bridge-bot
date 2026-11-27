import asyncio
import logging

import discord
from dotenv import load_dotenv
from telegram.ext import Application

from src.config import ConfigurationError, Settings
from src.messages import missing_env_vars
from src.platforms.discord_adapter import register_discord_handlers
from src.platforms.telegram_adapter import register_telegram_handlers


async def run_services(
    discord_bot: discord.Client,
    telegram_application: Application,
    discord_token: str,
) -> None:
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


def main() -> None:
    load_dotenv()

    try:
        settings = Settings.from_environment()
    except ConfigurationError as error:
        if error.missing_variables:
            print(missing_env_vars)
            for variable in error.missing_variables:
                print(f" - {variable}")
        else:
            print(error)
        raise SystemExit(1) from None

    intents = discord.Intents.default()
    intents.message_content = True
    discord_bot = discord.Client(intents=intents)
    telegram_application = Application.builder().token(settings.telegram_token).build()

    register_discord_handlers(discord_bot, telegram_application.bot, settings)
    register_telegram_handlers(telegram_application, discord_bot, settings)

    try:
        asyncio.run(
            run_services(discord_bot, telegram_application, settings.discord_token)
        )
    except KeyboardInterrupt:
        print("--- CTRL + C Detected ---")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )
    main()
