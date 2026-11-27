import asyncio
import sys
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch


class FakeDiscordFile:
    def __init__(self, file_object, filename):
        self.fp = file_object
        self.filename = filename


class FakeFilter:
    def __and__(self, other):
        return self

    def __invert__(self):
        return self


class FakeMessageHandler:
    def __init__(self, filters, callback):
        self.filters = filters
        self.callback = callback


class FakeCommandHandler:
    def __init__(self, command, callback):
        self.command = command
        self.callback = callback


class FakeApplication:
    def __init__(self):
        self.handlers = []
        self.error_handler = None

    def add_handler(self, handler):
        self.handlers.append(handler)

    def add_error_handler(self, handler):
        self.error_handler = handler


class FakeDiscordClient:
    def __init__(self):
        self.user = object()
        self.events = {}

    def event(self, callback):
        self.events[callback.__name__] = callback
        return callback


def install_platform_stubs():
    """Import adapters without requiring installed SDKs or live credentials."""
    discord = types.ModuleType("discord")
    discord.Client = FakeDiscordClient
    discord.File = FakeDiscordFile
    discord.User = type("User", (), {})
    discord.Member = type("Member", (), {})
    discord.Message = type("Message", (), {})
    discord.abc = types.SimpleNamespace(
        Messageable=type("Messageable", (), {})
    )
    discord.Intents = type(
        "Intents",
        (),
        {"default": classmethod(lambda cls: types.SimpleNamespace())},
    )

    telegram = types.ModuleType("telegram")
    telegram.Bot = type("Bot", (), {})
    telegram.Message = type("Message", (), {})
    telegram.Update = type("Update", (), {})
    telegram_constants = types.ModuleType("telegram.constants")
    telegram_constants.ParseMode = type(
        "ParseMode", (), {"MARKDOWN_V2": "MarkdownV2"}
    )

    telegram_ext = types.ModuleType("telegram.ext")
    telegram_ext.Application = type("Application", (), {})
    telegram_ext.CommandHandler = FakeCommandHandler
    telegram_ext.MessageHandler = FakeMessageHandler
    telegram_ext.ContextTypes = type(
        "ContextTypes",
        (),
        {"DEFAULT_TYPE": object},
    )
    telegram_ext.filters = types.SimpleNamespace(
        TEXT=FakeFilter(),
        COMMAND=FakeFilter(),
        PHOTO=FakeFilter(),
        Sticker=types.SimpleNamespace(ALL=FakeFilter()),
        VIDEO=FakeFilter(),
        VOICE=FakeFilter(),
    )

    dotenv = types.ModuleType("dotenv")
    dotenv.load_dotenv = lambda: None

    logger = types.ModuleType("src.terminal_logger")
    logger.dprint = lambda text: None
    logger.tprint = lambda text: None

    modules = {
        "discord": discord,
        "dotenv": dotenv,
        "telegram": telegram,
        "telegram.constants": telegram_constants,
        "telegram.ext": telegram_ext,
        "src.terminal_logger": logger,
    }

    with patch.dict(sys.modules, modules):
        import src.platforms.telegram_adapter as telegram_adapter
        from main import run_services
        from src.bridge import (
            discord_author_name,
            forward_discord_message,
            forward_telegram_media,
            forward_telegram_text,
            telegram_author_name,
        )
        from src.config import ConfigurationError, Settings
        from src.platforms.discord_adapter import register_discord_handlers
        from src.platforms.telegram_adapter import (
            download_telegram_file,
            is_allowed_telegram_chat,
            register_telegram_handlers,
        )

    return {
        "ConfigurationError": ConfigurationError,
        "Settings": Settings,
        "run_services": run_services,
        "discord_author_name": discord_author_name,
        "telegram_author_name": telegram_author_name,
        "forward_discord_message": forward_discord_message,
        "forward_telegram_text": forward_telegram_text,
        "forward_telegram_media": forward_telegram_media,
        "download_telegram_file": download_telegram_file,
        "is_allowed_telegram_chat": is_allowed_telegram_chat,
        "register_discord_handlers": register_discord_handlers,
        "register_telegram_handlers": register_telegram_handlers,
        "telegram_adapter": telegram_adapter,
    }


BOT = install_platform_stubs()


def make_settings():
    return BOT["Settings"].from_environment(
        {
            "DISCORD_BOT_TOKEN": "discord-token",
            "TELEGRAM_BOT_TOKEN": "telegram-token",
            "TELEGRAM_CHAT_ID": "123",
            "DISCORD_CHANNEL_ID": "456",
        }
    )


class ConfigurationTests(unittest.TestCase):
    def test_settings_load_required_values_and_parse_chat_ids(self):
        settings = make_settings()

        self.assertEqual(settings.discord_token, "discord-token")
        self.assertEqual(settings.telegram_token, "telegram-token")
        self.assertEqual(settings.telegram_chat_id, 123)
        self.assertEqual(settings.discord_channel_id, 456)

    def test_settings_report_missing_values(self):
        with self.assertRaises(BOT["ConfigurationError"]) as raised:
            BOT["Settings"].from_environment({})

        self.assertEqual(
            raised.exception.missing_variables,
            (
                "DISCORD_BOT_TOKEN",
                "TELEGRAM_BOT_TOKEN",
                "TELEGRAM_CHAT_ID",
                "DISCORD_CHANNEL_ID",
            ),
        )

    def test_settings_reject_invalid_chat_ids(self):
        environment = {
            "DISCORD_BOT_TOKEN": "discord-token",
            "TELEGRAM_BOT_TOKEN": "telegram-token",
            "TELEGRAM_CHAT_ID": "not-an-id",
            "DISCORD_CHANNEL_ID": "456",
        }

        with self.assertRaisesRegex(BOT["ConfigurationError"], "must be integers"):
            BOT["Settings"].from_environment(environment)


class BridgeTests(unittest.TestCase):
    def test_discord_text_is_sent_to_telegram(self):
        telegram_bot = Mock(send_message=AsyncMock())
        message = types.SimpleNamespace(
            author=types.SimpleNamespace(display_name="Alice"),
            content="hello",
            attachments=[],
        )

        asyncio.run(
            BOT["forward_discord_message"](message, telegram_bot, make_settings())
        )

        telegram_bot.send_message.assert_awaited_once_with(
            chat_id=123,
            text="Alice: hello",
        )

    def test_discord_attachments_are_sent_to_telegram_as_links(self):
        telegram_bot = Mock(send_message=AsyncMock())
        message = types.SimpleNamespace(
            author=types.SimpleNamespace(display_name="Alice"),
            attachments=[
                types.SimpleNamespace(url="https://example.test/image.png"),
                types.SimpleNamespace(url="https://example.test/file.zip"),
            ],
        )

        asyncio.run(
            BOT["forward_discord_message"](message, telegram_bot, make_settings())
        )

        self.assertEqual(telegram_bot.send_message.await_count, 2)
        self.assertEqual(
            [call.kwargs["text"] for call in telegram_bot.send_message.await_args_list],
            [
                "Alice: https://example.test/image.png",
                "Alice: https://example.test/file.zip",
            ],
        )

    def test_telegram_text_is_sent_to_discord(self):
        channel = types.SimpleNamespace(send=AsyncMock())
        discord_bot = Mock()
        discord_bot.get_channel.return_value = channel
        message = types.SimpleNamespace(
            from_user=types.SimpleNamespace(username="bob"),
            text="hello",
        )

        asyncio.run(
            BOT["forward_telegram_text"](message, discord_bot, make_settings())
        )

        discord_bot.get_channel.assert_called_once_with(456)
        channel.send.assert_awaited_once_with("bob: hello")

    def test_telegram_media_is_sent_with_expected_filename_and_caption(self):
        cases = (
            ("photo caption", None, "Alice: photo caption", "image.png"),
            (None, "sent a sticker", "Alice sent a sticker:", "sticker.png"),
            ("video caption", None, "Alice: video caption", "video.mp4"),
            (None, None, "Alice:", "voice.ogg"),
        )

        for caption, label, expected_text, filename in cases:
            with self.subTest(filename=filename):
                channel = types.SimpleNamespace(send=AsyncMock())
                discord_bot = Mock()
                discord_bot.get_channel.return_value = channel
                content = types.SimpleNamespace()

                asyncio.run(
                    BOT["forward_telegram_media"](
                        "Alice",
                        content,
                        filename,
                        discord_bot,
                        make_settings(),
                        caption=caption,
                        label=label,
                    )
                )

                args, kwargs = channel.send.await_args
                self.assertEqual(args[0], expected_text)
                self.assertEqual(kwargs["file"].filename, filename)
                self.assertIs(kwargs["file"].fp, content)

    def test_platform_author_names_have_fallbacks(self):
        discord_author = types.SimpleNamespace(
            display_name=None,
            nick=None,
            name=None,
        )
        telegram_user = types.SimpleNamespace(
            username=None,
            first_name="Ada",
            last_name="Lovelace",
        )

        self.assertEqual(BOT["discord_author_name"](discord_author), "Unknown user")
        self.assertEqual(BOT["telegram_author_name"](telegram_user), "Ada Lovelace")


class PlatformAdapterTests(unittest.TestCase):
    def test_discord_adapter_registers_events_and_forwards_messages(self):
        client = FakeDiscordClient()
        telegram_bot = Mock(send_message=AsyncMock())
        settings = make_settings()
        BOT["register_discord_handlers"](client, telegram_bot, settings)
        message = types.SimpleNamespace(
            author=types.SimpleNamespace(bot=False, display_name="Alice"),
            channel=types.SimpleNamespace(id=settings.discord_channel_id),
            attachments=[],
            content="hello",
        )

        asyncio.run(client.events["on_message"](message))

        telegram_bot.send_message.assert_awaited_once_with(
            chat_id=settings.telegram_chat_id,
            text="Alice: hello",
        )

    def test_telegram_handlers_reject_updates_from_other_chats(self):
        application = FakeApplication()
        discord_bot = Mock()
        settings = make_settings()
        BOT["register_telegram_handlers"](application, discord_bot, settings)
        handlers = [
            handler
            for handler in application.handlers
            if isinstance(handler, FakeMessageHandler)
        ]
        self.assertEqual(len(handlers), 5)

        update = types.SimpleNamespace(
            effective_chat=types.SimpleNamespace(id=999),
            effective_message=Mock(),
        )
        context = types.SimpleNamespace(bot=types.SimpleNamespace(get_file=AsyncMock()))

        for handler in handlers:
            with self.subTest(handler=type(handler.callback).__name__):
                asyncio.run(handler.callback(update, context))

        context.bot.get_file.assert_not_awaited()
        discord_bot.get_channel.assert_not_called()

    def test_telegram_file_download_uses_async_sdk(self):
        telegram_file = types.SimpleNamespace(
            download_as_bytearray=AsyncMock(return_value=bytearray(b"file bytes"))
        )
        context = types.SimpleNamespace(
            bot=types.SimpleNamespace(get_file=AsyncMock(return_value=telegram_file))
        )

        content = asyncio.run(BOT["download_telegram_file"](context, "file-id"))

        context.bot.get_file.assert_awaited_once_with("file-id")
        telegram_file.download_as_bytearray.assert_awaited_once()
        self.assertEqual(content.getvalue(), b"file bytes")

    def test_telegram_error_handler_logs_exception_safely(self):
        context = types.SimpleNamespace(error=RuntimeError("network failure"))
        update = types.SimpleNamespace(effective_message=types.SimpleNamespace())

        with patch.object(BOT["telegram_adapter"], "tprint") as log:
            asyncio.run(BOT["telegram_adapter"].error_handler(update, context))
            asyncio.run(BOT["telegram_adapter"].error_handler(None, None))

        self.assertEqual(log.call_count, 2)
        self.assertIn("network failure", log.call_args_list[0].args[0])
        self.assertEqual(log.call_args_list[1].args[0], "Update None caused error: None")


class ServiceLifecycleTests(unittest.TestCase):
    def test_run_services_starts_and_stops_both_clients(self):
        updater = types.SimpleNamespace(
            start_polling=AsyncMock(),
            stop=AsyncMock(),
        )
        telegram_application = types.SimpleNamespace(
            updater=updater,
            initialize=AsyncMock(),
            start=AsyncMock(),
            stop=AsyncMock(),
            shutdown=AsyncMock(),
        )
        discord_bot = types.SimpleNamespace(
            start=AsyncMock(),
            close=AsyncMock(),
        )

        asyncio.run(BOT["run_services"](discord_bot, telegram_application, "token"))

        telegram_application.initialize.assert_awaited_once()
        updater.start_polling.assert_awaited_once()
        telegram_application.start.assert_awaited_once()
        discord_bot.start.assert_awaited_once_with("token")
        updater.stop.assert_awaited_once()
        telegram_application.stop.assert_awaited_once()
        telegram_application.shutdown.assert_awaited_once()
        discord_bot.close.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
