# External libraries
from os import getenv

# My Libraries
from src.terminal_logger import dprint
from src.messages import help_cmd_telegram, loading_logic

# Methods

def get_discord_author_name(author):
    """Return a useful Discord display name even when the server nickname is unset."""
    return (
        getattr(author, "display_name", None)
        or getattr(author, "nick", None)
        or getattr(author, "name", None)
        or "Unknown user"
    )


def print_msg_on_console(message):
    if message.attachments != []: # Si hay attachment, tiene link
        for elem in message.attachments:
            dprint(f"{get_discord_author_name(message.author)}: {elem.url}")
    else: # Si no hay attachment, probablemente es solo texto...
        dprint(f"{get_discord_author_name(message.author)}: {message.content}")

async def build_and_send_telegram_message(tgBot, message):
    '''
    Crea y envia un mensaje a telegram
    '''
    await tgBot.send_message(
        chat_id=getenv("TELEGRAM_CHAT_ID"),
        text=f"{get_discord_author_name(message.author)}: {message.content}",
    )

async def send_attachments_to_telegram(tgBot, message):
    '''
        Crea y envia videos/imagenes como un link a telegram
    '''
    for elem in message.attachments:
        await tgBot.send_message(
            chat_id=getenv("TELEGRAM_CHAT_ID"),
            text=f"{get_discord_author_name(message.author)}: {elem.url}",
        )

# Load Methods
def load_discord_logic(client, telegramBot):

    dprint(loading_logic)

    @client.event
    async def on_ready():
        dprint('Sesión iniciada correctamente en discord como {0.user}'.format(client))

    @client.event
    async def on_message(message):
        # Ignorar si el autor del mensaje es el bot
        if message.author == client.user: 
            return
        
        # Si mensaje es enviado en el canal indicado...
        if message.channel.id == int(getenv("DISCORD_CHANNEL_ID")):
    
            # printear mensaje en consola
            print_msg_on_console(message)

            # Si no tiene adjuntos...
            if len(message.attachments) == 0:

                # construir y enviar mensaje a telegram
                await build_and_send_telegram_message(telegramBot, message)
            
            # Si tiene adjuntos...
            else:
                # enviar attachments como links
                await send_attachments_to_telegram(telegramBot, message)

            
    



