
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "NyayaDesk"
    APP_ENV: str = "development"

    DATABASE_URL: str
    MONGODB_URL: str

    # JWT Authentication Configuration
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # AI Provider Configuration
    AI_PROVIDER: str = "gemini"
    AI_MODEL: str = "gemini-3.8-flash"

    # Gemini Configuration
    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""

    # Ollama Configuration (Backup Provider)
    OLLAMA_URL: str = "http://localhost:11434/api/generate"
    OLLAMA_MODEL: str = "qwen3:4b-q4_K_M"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "NyayaDesk"
    APP_ENV: str = "development"

    # Database Configuration
    DATABASE_URL: str
    MONGODB_URL: str

    # Cloudinary Configuration
    CLOUDINARY_CLOUD_NAME: str
    CLOUDINARY_API_KEY: str
    CLOUDINARY_API_SECRET: str

    # JWT Authentication Configuration
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # AI Provider Configuration
    AI_PROVIDER: str = "gemini"
    AI_MODEL: str = "gemini-3.8-flash"

    # Gemini Configuration
    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""

    # Ollama Configuration (Backup Provider)
    OLLAMA_URL: str = "http://localhost:11434/api/generate"
    OLLAMA_MODEL: str = "qwen3:4b-q4_K_M"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
