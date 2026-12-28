
import os
from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseModel):

    model_config = ConfigDict(hide_input_in_errors=True)

    ollama_base_url: HttpUrl
    ollama_model: str = Field(min_length=1)
    tavily_api_key: SecretStr = Field(min_length=1)


def get_settings() -> Settings:

    values = {
        **dotenv_values(PROJECT_ROOT / ".env"),
        **os.environ
    }

    return Settings.model_validate({
        "ollama_base_url": values.get("OLLAMA_BASE_URL"),
        "ollama_model": values.get("OLLAMA_MODEL"),
        "tavily_api_key": values.get("TAVILY_API_KEY")
    })
