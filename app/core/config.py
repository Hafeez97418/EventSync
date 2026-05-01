from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    REDIS_URL: str

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()  # type: ignore NOTE: this comment is only for the linter to ignore the fact that we are instantiating the Settings class without any arguments, which is valid because it will read from the .env file as specified in the model_config.
