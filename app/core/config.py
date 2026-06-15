from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    app_name: str = "QuizPlatform"
    debug: bool = True
    database_url: str = "postgresql+asyncpg://user:password@localhost:5432/quizplatform"
    jwt_secret_key: str = "secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 120


settings = Settings()