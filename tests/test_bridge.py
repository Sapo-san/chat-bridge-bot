import asyncio
import sys
import types
import unittest
from contextlib import redirect_stdout
from io import BytesIO, StringIO
from unittest.mock import AsyncMock, Mock, patch


class FakeDiscordFile:
    def __init__(self, file_object, filename):
        self.fp = file_object
        self.filename = filename


class FakeMessageHandler:
    def __init__(self, filters, callback):
        self.filters = filters
        self.callback = callback


class FakeFilter:
    def __and__(self, other):
        return self

    def __invert__(self):
        return self


class FakeCommandHandler:
    def __init__(self, command, callback):
        self.command = command
        self.callback = callback


class FakeDispatcher:
    def __init__(self):
        self.handlers = []
        self.error_handler = None

    def add_handler(self, handler):
        self.handlers.append(handler)

    def add_error_handler(self, handler):
        self.error_handler = handler


def install_platform_stubs():
    """Load bot modules without requiring live platform SDK installations."""
    discord = types.ModuleType("discord")
    discord.Client = type("Client", (), {})
    discord.File = FakeDiscordFile
    discord.Intents = type(
        "Intents",
        (),
        {"default": classmethod(lambda cls: types.SimpleNamespace())},
    )

    telegram = types.ModuleType("telegram")
    telegram_constants = types.ModuleType("telegram.constants")
    telegram_constants.ParseMode = type(
        "ParseMode", (), {"MARKDOWN_V2": "MarkdownV2"}
    )

    telegram_ext = types.ModuleType("telegram.ext")
    telegram_ext.Application = type("Application", (), {})
    telegram_ext.CommandHandler = FakeCommandHandler
    telegram_ext.MessageHandler = FakeMessageHandler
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
        from main import run_services, verify_env
        from src.discordBot import (
            build_and_send_telegram_message,
            get_discord_author_name,
            send_attachments_to_telegram,
        )
        import src.telegramBot as telegram_bot_module
        from src.telegramBot import (
            build_and_send_discord_message,
            download_telegram_file,
            get_telegram_author_name,
            load_telegram_logic,
            send_discord_audio,
            send_discord_image,
            send_discord_sticker,
            send_discord_video,
            is_allowed_telegram_chat,
        )

    return {
        "verify_env": verify_env,
        "build_and_send_telegram_message": build_and_send_telegram_message,
        "get_discord_author_name": get_discord_author_name,
        "send_attachments_to_telegram": send_attachments_to_telegram,
        "build_and_send_discord_message": build_and_send_discord_message,
        "download_telegram_file": download_telegram_file,
        "get_telegram_author_name": get_telegram_author_name,
        "telegram_bot_module": telegram_bot_module,
        "send_discord_audio": send_discord_audio,
        "send_discord_image": send_discord_image,
        "send_discord_sticker": send_discord_sticker,
        "send_discord_video": send_discord_video,
        "is_allowed_telegram_chat": is_allowed_telegram_chat,
        "load_telegram_logic": load_telegram_logic,
        "run_services": run_services,
    }


BOT_FUNCTIONS = install_platform_stubs()


class ConfigurationTests(unittest.TestCase):
    def test_verify_env_succeeds_when_all_required_values_are_set(self):
        required_values = {
            "DISCORD_BOT_TOKEN": "discord-token",
            "TELEGRAM_BOT_TOKEN": "telegram-token",
            "TELEGRAM_CHAT_ID": "123",
            "DISCORD_CHANNEL_ID": "456",
        }

        with patch.dict("os.environ", required_values, clear=True):
            output = StringIO()
            with redirect_stdout(output):
                result = BOT_FUNCTIONS["verify_env"]()

        self.assertTrue(result)
        self.assertEqual(output.getvalue(), "")

    def test_verify_env_lists_missing_values(self):
        with patch.dict("os.environ", {}, clear=True):
            output = StringIO()
            with redirect_stdout(output):
                result = BOT_FUNCTIONS["verify_env"]()

        self.assertFalse(result)
        for variable in (
            "DISCORD_BOT_TOKEN",
            "TELEGRAM_BOT_TOKEN",
            "TELEGRAM_CHAT_ID",
            "DISCORD_CHANNEL_ID",
        ):
            self.assertIn(variable, output.getvalue())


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

        asyncio.run(
            BOT_FUNCTIONS["run_services"](
                discord_bot,
                telegram_application,
                "discord-token",
            )
        )

        telegram_application.initialize.assert_awaited_once()
        updater.start_polling.assert_awaited_once()
        telegram_application.start.assert_awaited_once()
        discord_bot.start.assert_awaited_once_with("discord-token")
        updater.stop.assert_awaited_once()
        telegram_application.stop.assert_awaited_once()
        telegram_application.shutdown.assert_awaited_once()
        discord_bot.close.assert_awaited_once()


class TextBridgeTests(unittest.TestCase):
    def test_discord_text_is_sent_to_telegram(self):
        telegram_bot = Mock(send_message=AsyncMock())
        message = types.SimpleNamespace(
            author=types.SimpleNamespace(nick="alice"),
            content="hello from Discord",
        )

        with patch.dict("os.environ", {"TELEGRAM_CHAT_ID": "123"}):
            asyncio.run(
                BOT_FUNCTIONS["build_and_send_telegram_message"](
                    telegram_bot, message
                )
            )

        telegram_bot.send_message.assert_awaited_once_with(
            chat_id="123",
            text="alice: hello from Discord",
        )

    def test_discord_author_without_nickname_uses_display_name(self):
        telegram_bot = Mock(send_message=AsyncMock())
        message = types.SimpleNamespace(
            author=types.SimpleNamespace(nick=None, display_name="Alice"),
            content="hello",
        )

        with patch.dict("os.environ", {"TELEGRAM_CHAT_ID": "123"}):
            asyncio.run(
                BOT_FUNCTIONS["build_and_send_telegram_message"](
                    telegram_bot, message
                )
            )

        telegram_bot.send_message.assert_awaited_once_with(
            chat_id="123",
            text="Alice: hello",
        )

    def test_discord_author_without_any_name_uses_fallback(self):
        author = types.SimpleNamespace(nick=None, display_name=None, name=None)

        self.assertEqual(
            BOT_FUNCTIONS["get_discord_author_name"](author),
            "Unknown user",
        )

    def test_telegram_text_is_sent_to_discord(self):
        channel = types.SimpleNamespace(send=AsyncMock())
        discord_bot = Mock()
        discord_bot.get_channel.return_value = channel
        message = {
            "from_user": types.SimpleNamespace(username="bob"),
            "text": "hello from Telegram",
        }

        with patch.dict("os.environ", {"DISCORD_CHANNEL_ID": "456"}):
            asyncio.run(
                BOT_FUNCTIONS["build_and_send_discord_message"](
                    types.SimpleNamespace(**message), discord_bot
                )
            )

        discord_bot.get_channel.assert_called_once_with(456)
        channel.send.assert_awaited_once_with("bob: hello from Telegram")

    def test_telegram_text_without_username_uses_person_name(self):
        channel = types.SimpleNamespace(send=AsyncMock())
        discord_bot = Mock()
        discord_bot.get_channel.return_value = channel
        message = {
            "from_user": types.SimpleNamespace(
                username=None,
                first_name="Ada",
                last_name="Lovelace",
            ),
            "text": "hello",
        }

        with patch.dict("os.environ", {"DISCORD_CHANNEL_ID": "456"}):
            asyncio.run(
                BOT_FUNCTIONS["build_and_send_discord_message"](
                    types.SimpleNamespace(**message), discord_bot
                )
            )

        channel.send.assert_awaited_once_with("Ada Lovelace: hello")

    def test_telegram_author_without_name_uses_fallback(self):
        self.assertEqual(
            BOT_FUNCTIONS["get_telegram_author_name"](
                types.SimpleNamespace(username=None, first_name=None, last_name=None)
            ),
            "Unknown user",
        )


class TelegramChatAuthorizationTests(unittest.TestCase):
    def test_only_configured_chat_is_authorized(self):
        update = types.SimpleNamespace(effective_chat=types.SimpleNamespace(id=123))

        with patch.dict("os.environ", {"TELEGRAM_CHAT_ID": "123"}):
            self.assertTrue(BOT_FUNCTIONS["is_allowed_telegram_chat"](update))

        update.effective_chat.id = 456
        with patch.dict("os.environ", {"TELEGRAM_CHAT_ID": "123"}):
            self.assertFalse(BOT_FUNCTIONS["is_allowed_telegram_chat"](update))

    def test_all_forwarding_handlers_ignore_other_chats(self):
        dispatcher = FakeDispatcher()
        application = dispatcher
        discord_bot = Mock()
        BOT_FUNCTIONS["load_telegram_logic"](application, discord_bot)
        forwarding_handlers = [
            handler
            for handler in dispatcher.handlers
            if isinstance(handler, FakeMessageHandler)
        ]
        self.assertEqual(len(forwarding_handlers), 5)

        update = types.SimpleNamespace(
            effective_chat=types.SimpleNamespace(id=999),
            message=Mock(),
        )
        context = types.SimpleNamespace(bot=types.SimpleNamespace(get_file=Mock()))

        with patch.dict("os.environ", {"TELEGRAM_CHAT_ID": "123"}):
            for handler in forwarding_handlers:
                with self.subTest(
                    handler=getattr(handler.callback, "__name__", "partial")
                ):
                    asyncio.run(handler.callback(update, context))

        context.bot.get_file.assert_not_called()
        discord_bot.get_channel.assert_not_called()

    def test_error_handler_logs_non_string_error_and_missing_update(self):
        dispatcher = FakeDispatcher()
        BOT_FUNCTIONS["load_telegram_logic"](dispatcher, Mock())
        update = types.SimpleNamespace(
            effective_message=types.SimpleNamespace(text="message")
        )
        context = types.SimpleNamespace(error=RuntimeError("network failure"))

        with patch.object(BOT_FUNCTIONS["telegram_bot_module"], "tprint") as log:
            asyncio.run(dispatcher.error_handler(update, context))
            asyncio.run(dispatcher.error_handler(None, None))

        self.assertEqual(log.call_count, 2)
        self.assertIn("network failure", log.call_args_list[0].args[0])
        self.assertEqual(log.call_args_list[1].args[0], "Update None caused error: None")


class MediaBridgeTests(unittest.TestCase):
    def test_telegram_file_download_uses_async_api(self):
        telegram_file = types.SimpleNamespace(
            download_as_bytearray=AsyncMock(return_value=bytearray(b"file bytes"))
        )
        context = types.SimpleNamespace(
            bot=types.SimpleNamespace(get_file=AsyncMock(return_value=telegram_file))
        )

        result = asyncio.run(
            BOT_FUNCTIONS["download_telegram_file"](context, "file-id")
        )

        context.bot.get_file.assert_awaited_once_with("file-id")
        telegram_file.download_as_bytearray.assert_awaited_once()
        self.assertEqual(result.getvalue(), b"file bytes")

    def test_discord_attachments_are_sent_to_telegram_as_links(self):
        telegram_bot = Mock(send_message=AsyncMock())
        message = types.SimpleNamespace(
            author=types.SimpleNamespace(nick="alice"),
            attachments=[
                types.SimpleNamespace(url="https://example.test/image.png"),
                types.SimpleNamespace(url="https://example.test/file.zip"),
            ],
        )

        with patch.dict("os.environ", {"TELEGRAM_CHAT_ID": "123"}):
            asyncio.run(
                BOT_FUNCTIONS["send_attachments_to_telegram"](telegram_bot, message)
            )

        self.assertEqual(
            telegram_bot.send_message.call_args_list,
            [
                unittest.mock.call(
                    chat_id="123",
                    text="alice: https://example.test/image.png",
                ),
                unittest.mock.call(
                    chat_id="123",
                    text="alice: https://example.test/file.zip",
                ),
            ],
        )

    def test_telegram_media_is_sent_to_discord_as_files(self):
        cases = (
            (
                "send_discord_image",
                "photo caption",
                "bob: photo caption",
                "image_from_telegram.png",
            ),
            (
                "send_discord_sticker",
                None,
                "bob sent a sticker:",
                "image_from_telegram.png",
            ),
            (
                "send_discord_video",
                "video caption",
                "bob: video caption",
                "video_from_telegram.mp4",
            ),
            ("send_discord_audio", None, "bob:", "voice_message.ogg"),
        )

        for function_name, caption, expected_content, expected_filename in cases:
            with self.subTest(media=function_name):
                channel = types.SimpleNamespace(send=AsyncMock())
                discord_bot = Mock()
                discord_bot.get_channel.return_value = channel
                content = BytesIO(b"sample media")

                with patch.dict("os.environ", {"DISCORD_CHANNEL_ID": "456"}):
                    if function_name == "send_discord_image":
                        coroutine = BOT_FUNCTIONS[function_name](
                            "bob", caption, content, discord_bot
                        )
                    elif function_name == "send_discord_video":
                        coroutine = BOT_FUNCTIONS[function_name](
                            "bob", caption, content, discord_bot
                        )
                    else:
                        coroutine = BOT_FUNCTIONS[function_name](
                            "bob", content, discord_bot
                        )

                    asyncio.run(coroutine)

                channel.send.assert_awaited_once()
                args, kwargs = channel.send.await_args
                self.assertEqual(args[0], expected_content)
                self.assertEqual(kwargs["file"].filename, expected_filename)
                self.assertIs(kwargs["file"].fp, content)


if __name__ == "__main__":
    unittest.main()
