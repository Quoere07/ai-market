from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    llm_api_key: str
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()