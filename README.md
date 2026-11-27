# PDE Bot
## Version 0.1.0
Puente para chats de Discord y Telegram. Hice este mini proyecto para ejercitar mis conocimientos de python y aprender sobre el funcionamiento de las APIs de Telegram y Discord. 

## Funcionalidades actuales
- Puente Telegram <---> Discord
    * Envio de texto funcional
    * Envio de imágenes
        * Discord -> Telegram: Envia URL de la imagen (Telegram carga la preview)
        * Telegram -> Discord: Envia la imagen
    * Envio de videos:
        * Discord -> Telegram: Envia URL de del video (Telegram carga la preview)
        * Telegram -> Discord: Envia el video
    * Envio de stickers:
        * Telegram -> Discord: Envia el sticker como una imagen
    * Envio de mensajes de voz:
        * Telegram -> Discord: Envia el mensaje como un archivo de voz
    * Envio de archivos\*:
        * Discord -> Telegram: Manda la url del archivo.


- Logs en consola son coloreados por plataforma
    * Errores/Logging por defecto de Python se imprime en el color predeterminado de la consola.
    * Mensajes originados en Telegram se imprimen en azul
    * Mensajes originados en Discord se imprimen en Morado

## Funcionalidades planeadas (sin fecha)
- Puente a chat de Whatsapp

## Descripción de la implementación
Discord y Telegram se ejecutan en el mismo event loop asíncrono. Cuando una instancia recibe un mensaje, el bot lo imprime en consola y lo reenvía a la otra plataforma.

## Dependencias
Requiere Python 3.15.2.

Versiones de las dependencias:

```bash
colorama              0.4.6
discord.py            2.7.1
python-dotenv         1.2.4
python-telegram-bot   22.8
```
## Para iniciar el bot
En carpeta raiz, crear archivo ```.env``` con las siguientes variables:
- DISCORD_BOT_TOKEN -> token del bot (Ver en [Discord Developer Portal](https://discord.com/developers/applications/))
- TELEGRAM_BOT_TOKEN -> token del bot (Hablar con Telegram Bot Father)
- TELEGRAM_CHAT_ID -> id del chat de Telegram al que se le hará puente (Como obtener ID del chat [aquí](https://stackoverflow.com/questions/32423837/telegram-bot-how-to-get-a-group-chat-id))
- DISCORD_CHANNEL_ID -> id del canal del servidor de Discord al que se le hará puente

Los mensajes predeterminados del bot ya están incluidos en el proyecto; no es necesario crear archivos adicionales.
En el Discord Developer Portal, habilitar **Message Content Intent** para la aplicación del bot.

Con Python 3.15.2 instalado, crear y activar un entorno virtual e instalar las dependencias:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Iniciar el bot con ```python main.py```.

## Ejecutar pruebas
Desde la carpeta raiz, ejecutar ```python -m unittest discover -v```. Las pruebas usan dobles de prueba para no necesitar tokens ni conectarse a Discord o Telegram.
