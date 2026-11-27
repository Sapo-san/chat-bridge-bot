"""Application configuration loaded from environment variables."""

from collections.abc import Mapping
from dataclasses import dataclass
from os import environ


class ConfigurationError(ValueError):
    """Raised when required environment configuration is missing or invalid."""

    def __init__(
        self,
        message: str,
        *,
        missing_variables: tuple[str, ...] = (),
    ) -> None:
        super().__init__(message)
        self.missing_variables: tuple[str, ...] = tuple(missing_variables)


@dataclass(frozen=True, slots=True)
class Settings:
    discord_token: str
    telegram_token: str
    telegram_chat_id: int
    discord_channel_id: int

    @classmethod
    def from_environment(
        cls,
        environment: Mapping[str, str] | None = None,
    ) -> Settings:
        """Build validated settings from environment variables."""
        env = environ if environment is None else environment
        required = (
            "DISCORD_BOT_TOKEN",
            "TELEGRAM_BOT_TOKEN",
            "TELEGRAM_CHAT_ID",
            "DISCORD_CHANNEL_ID",
        )
        missing = tuple(name for name in required if not env.get(name))
        if missing:
            names = ", ".join(missing)
            raise ConfigurationError(
                f"Missing required environment variables: {names}",
                missing_variables=missing,
            )

        try:
            telegram_chat_id = int(env["TELEGRAM_CHAT_ID"])
            discord_channel_id = int(env["DISCORD_CHANNEL_ID"])
        except ValueError as error:
            raise ConfigurationError(
                "TELEGRAM_CHAT_ID and DISCORD_CHANNEL_ID must be integers."
            ) from error

        return cls(
            discord_token=env["DISCORD_BOT_TOKEN"],
            telegram_token=env["TELEGRAM_BOT_TOKEN"],
            telegram_chat_id=telegram_chat_id,
            discord_channel_id=discord_channel_id,
        )
