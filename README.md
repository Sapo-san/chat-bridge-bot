# PDE Bot

Puente entre un canal de Discord y un chat de Telegram. El proyecto usa Python 3.15.2 y ejecuta ambos clientes en el mismo event loop asíncrono.

## Funcionalidades

- Reenvía texto en ambas direcciones.
- Discord → Telegram: reenvía los enlaces de los archivos adjuntos.
- Telegram → Discord: reenvía fotos, stickers, videos y mensajes de voz.
- Limita los mensajes entrantes de Telegram al `TELEGRAM_CHAT_ID` configurado.
- Muestra logs de cada plataforma en consola.

## Estructura

- `src/config.py`: lectura y validación de variables de entorno.
- `src/bridge.py`: formateo y envío de mensajes entre plataformas.
- `src/platforms/discord_adapter.py`: eventos de Discord.
- `src/platforms/telegram_adapter.py`: handlers de Telegram.
- `tests/`: pruebas unitarias.

## Requisitos y dependencias

- Python **3.15.2**
- Versiones de runtime fijadas en `requirements.txt`:
  - `discord.py` 2.7.1
  - `python-telegram-bot` 22.8
  - `python-dotenv` 1.2.4
  - `colorama` 0.4.6

En el [Discord Developer Portal](https://discord.com/developers/applications/), activa **Message Content Intent** para la aplicación del bot. El bot también necesita acceso al canal configurado.

## Instalación y configuración

1. Crea y activa un entorno virtual con Python 3.15.2:

   ```bash
   python -m venv .venv
   ```

   Windows:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   macOS/Linux:

   ```bash
   source .venv/bin/activate
   ```

2. Instala las dependencias:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Copia `.env.example` a `.env` y configura:

   | Variable | Descripción |
   | --- | --- |
   | `DISCORD_BOT_TOKEN` | Token del bot de Discord. |
   | `TELEGRAM_BOT_TOKEN` | Token del bot de Telegram, obtenido de BotFather. |
   | `TELEGRAM_CHAT_ID` | ID numérico del chat de Telegram que se conectará. |
   | `DISCORD_CHANNEL_ID` | ID numérico del canal de Discord que se conectará. |

   No compartas ni subas `.env`; contiene credenciales.

4. Inicia el bot:

   ```bash
   python main.py
   ```

## Pruebas y calidad

Instala las herramientas de desarrollo:

```bash
python -m pip install -r requirements-dev.txt
```

Ejecuta las pruebas, el linter y el análisis de tipos:

```bash
python -m unittest discover -v
ruff check .
mypy
```

Las pruebas usan dobles de prueba y no requieren credenciales ni conexión a los servicios. GitHub Actions ejecuta estas comprobaciones en cada push y pull request.
