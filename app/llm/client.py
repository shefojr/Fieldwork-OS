
from typing import TypeVar

import requests
from pydantic import BaseModel, ValidationError

from app.config import get_settings


T = TypeVar("T", bound=BaseModel)


class LLMClient:

    def __init__(self):

        settings = get_settings()

        self.base_url = str(
            settings.ollama_base_url
        ).rstrip("/")

        self.model = settings.ollama_model

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: type[T],
        max_tokens: int = 768
    ) -> T:

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            "format": schema.model_json_schema(),
            "stream": False,
            "options": {
                "temperature": 0.1,
                "num_ctx": 4096,
                "num_predict": max_tokens
            }
        }

        try:

            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=(5, 180)
            )

            response.raise_for_status()

            data = response.json()

            if data.get("done_reason") == "length":
                raise RuntimeError(
                    "LLM response exceeded its token limit."
                )

            content = data["message"]["content"]

        except requests.RequestException as error:

            raise RuntimeError(
                f"Ollama request failed: {error}"
            ) from error

        except (KeyError, TypeError) as error:

            raise RuntimeError(
                "Ollama returned an unexpected response."
            ) from error

        try:

            return schema.model_validate_json(content)

        except ValidationError as error:

            raise RuntimeError(
                "The LLM response failed schema validation."
            ) from error
