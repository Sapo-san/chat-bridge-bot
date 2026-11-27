# External Libraries
from os import getenv
from telegram.ext import CommandHandler, MessageHandler, Filters
from telegram import ParseMode
from io import BytesIO
from discord import File


# My libraries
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


async def build_and_send_discord_message(msg, discordBot):
    '''
    Crea y envia un mensaje a Discord
    '''
    channel_id = int(getenv("DISCORD_CHANNEL_ID"))
    channel = discordBot.get_channel(channel_id)
    if channel:
        author = get_telegram_author_name(msg["from_user"])
        await channel.send(f"{author}: {msg['text']}")

async def send_discord_image(author, caption, img, discordBot):
    '''
    Envia una imagen a Discord
    '''
    # Procesar imagen
    processed_img = File(img, "image_from_telegram.png")

    # Enviarla al canal
    channel_id = int(getenv("DISCORD_CHANNEL_ID"))
    channel = discordBot.get_channel(channel_id)

    if caption == None:
        caption = ""

    if channel:
        await channel.send(f"{author}: {caption}", file=processed_img)

async def send_discord_sticker(author, img, discordBot):
    '''
        Envia un sticker a Discord (como una imagen)
    '''
    # Procesar sticker (?)
    processed_img = File(img, "image_from_telegram.png")

    # Enviarla al canal
    channel_id = int(getenv("DISCORD_CHANNEL_ID"))
    channel = discordBot.get_channel(channel_id)

    if channel:
        await channel.send(f"{author} {m.sending_sticker}:", file=processed_img)

async def send_discord_video(author, caption, video, discordBot):
    '''
        Envia un video a Discord
    '''
    # Procesar video
    processed_img = File(video, "video_from_telegram.mp4")

    # Enviarla al canal
    channel_id = int(getenv("DISCORD_CHANNEL_ID"))
    channel = discordBot.get_channel(channel_id)

    if caption == None:
        caption = ""

    if channel:
        await channel.send(f"{author}: {caption}", file=processed_img)

async def send_discord_audio(author, audio, discordBot):
    '''
        Envia un audio a Discord
    '''
    # Procesar video
    processed_audio = File(audio, "voice_message.ogg")

    # Enviarla al canal
    channel_id = int(getenv("DISCORD_CHANNEL_ID"))
    channel = discordBot.get_channel(channel_id)

    if channel:
        await channel.send(f"{author}:", file=processed_audio)

def load_telegram_logic(updater, discordBot):
    tprint(m.loading_logic)

    ### Definición de handlers
    # ------ Comandos y Logging de errores ------
    def cmd_help(update, context):
        # responder comando de /help en telegram
        update.message.reply_text(text=m.help_cmd_telegram, parse_mode=ParseMode.MARKDOWN_V2)

    def non_cmd_error(update, context):
        # Logear el error sin asumir que el update o el error son cadenas.
        message = getattr(update, "effective_message", None)
        error = getattr(context, "error", None)
        tprint(f"Update {message!r} caused error: {error!r}")

    # ------ Funciones de Puente a Discord ------
    def read_and_resend_message(update, context):
        if not is_allowed_telegram_chat(update):
            return

        # Si es mensaje del grupo, registrarlo y reenviarlo a Discord.
        message_author = update['message']['from_user']
        author_name = get_telegram_author_name(message_author)
        tprint(f"{author_name}: {update['message']['text']}")
        discordBot.loop.create_task(
            build_and_send_discord_message(update['message'], discordBot)
        )
    
    def read_and_resend_photo(update, context):
        '''
            Envia imagen a discord
        '''
        if not is_allowed_telegram_chat(update):
            return

        img_file = context.bot.get_file(update.message.photo[-1].file_id)
        byte_img =  BytesIO(img_file.download_as_bytearray())

        photo_caption = update['message']['caption']
        message_author = get_telegram_author_name(update['message']['from_user'])

        # printeamos en consola el usuario y su mensaje
        if photo_caption != None:
            tprint(f'{message_author} {m.sending_image_1} (ID:{update.message.photo[-1].file_id}) {m.sending_image_2} {photo_caption}')
        else:
            tprint(f'{message_author} {m.sending_image_1} (ID:{update.message.photo[-1].file_id})')

        discordBot.loop.create_task(send_discord_image(message_author, photo_caption, byte_img, discordBot))

    def read_and_resend_sticker(update, context):
        '''
            Envia Sticker como imagen
        '''
        if not is_allowed_telegram_chat(update):
            return

        img_file = context.bot.get_file(update.message.sticker.file_id)
        byte_img =  BytesIO(img_file.download_as_bytearray())

        message_author = get_telegram_author_name(update['message']['from_user'])

        tprint(f'{message_author} {m.sending_sticker} (ID:{update.message.sticker.file_id})')

        discordBot.loop.create_task(send_discord_sticker(message_author, byte_img, discordBot))

    def read_and_resend_video(update, context):
        '''
            Envia video a discord
        '''
        if not is_allowed_telegram_chat(update):
            return

        video_file = context.bot.get_file(update.message.video.file_id)
        byte_video = BytesIO(video_file.download_as_bytearray())

        video_caption = update['message']['caption']
        message_author = get_telegram_author_name(update['message']['from_user'])

        # printeamos en consola el usuario y su mensaje
        if video_caption != None:
            tprint(f'{message_author} {m.sending_video_1} (ID:{update.message.video.file_id}) {m.sending_video_2} {video_caption}')
        else:
            tprint(f'{message_author} {m.sending_video_1} (ID:{update.message.video.file_id})')

        discordBot.loop.create_task(send_discord_video(message_author, video_caption, byte_video, discordBot))

    def read_and_resend_audio(update, context):
        '''
            Envia video a discord
        '''
        if not is_allowed_telegram_chat(update):
            return

        audio_file = context.bot.get_file(update.message.voice.file_id)
        byte_video = BytesIO(audio_file.download_as_bytearray())

        message_author = get_telegram_author_name(update['message']['from_user'])

        # printeamos en consola el usuario y su mensaje
        tprint(f'{message_author} {m.sending_voice} (ID:{update.message.voice.file_id})')

        discordBot.loop.create_task(send_discord_audio(message_author, byte_video, discordBot))
    ## Registrando handlers para el funcionamiento del bot 

    # Contestar comandos en telegram
    updater.dispatcher.add_handler(CommandHandler("help", cmd_help))

    # Añadiendo Handlers para que funcione el puente a discord
    updater.dispatcher.add_handler(MessageHandler(Filters.text, read_and_resend_message))
    updater.dispatcher.add_handler(MessageHandler(Filters.photo, read_and_resend_photo))
    updater.dispatcher.add_handler(MessageHandler(Filters.sticker, read_and_resend_sticker))
    updater.dispatcher.add_handler(MessageHandler(Filters.video, read_and_resend_video))
    updater.dispatcher.add_handler(MessageHandler(Filters.voice, read_and_resend_audio))

    # log all errors
    updater.dispatcher.add_error_handler(non_cmd_error)
