"""Клиент к текстовой модели через прокси с OpenAI-совместимым API."""

import os
import time

import httpx2
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

from app.config import load_env

MAX_ATTEMPTS = 3
RETRYABLE_STATUS = {408, 409, 429, 500, 502, 503, 504}
DEFAULT_MODEL = "openai/gpt-4o-mini"
DEFAULT_IMAGE_MODEL = "black-forest-labs/flux-3-image-klein"


class LLMError(Exception):
    """Модель не ответила или ответ нельзя использовать."""


class OpenAIClient:
    """Запросы к чат-модели. Повторяет вызов при обрыве сети и временных ошибках прокси."""

    def __init__(self, base_url: str, api_key: str, model: str = DEFAULT_MODEL) -> None:
        self.model = model
        # Системный прокси Windows (socks) httpx не понимает — ходим напрямую.
        self._client = OpenAI(
            base_url=base_url,
            api_key=api_key,
            default_headers={"Authorization": f"Bearer {api_key}"},
            timeout=120,
            http_client=httpx2.Client(trust_env=False, timeout=120),
        )

    @classmethod
    def from_env(cls) -> "OpenAIClient":
        load_env()
        base_url = os.getenv("BASE_URL", "").strip()
        api_key = os.getenv("API_KEY", "").strip()
        model = os.getenv("TEXT_MODEL", "").strip() or DEFAULT_MODEL
        if not base_url or not api_key:
            raise LLMError("В .env нужны BASE_URL и API_KEY")
        return cls(base_url=base_url, api_key=api_key, model=model)

    def complete(
        self,
        user_prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 1024,
    ) -> str:
        """Отправляет промпт и возвращает текст ответа."""
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_prompt})
        return self._complete(messages, max_tokens=max_tokens)

    def _complete(self, messages: list[dict[str, str]], max_tokens: int) -> str:
        last_error: Exception | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = self._client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    max_tokens=max_tokens,
                )
                content = response.choices[0].message.content if response.choices else None
                text = str(content).strip() if content else ""
                if not text:
                    raise LLMError("Модель вернула пустой ответ")
                return text
            except LLMError as error:
                last_error = error
            except (APIConnectionError, APITimeoutError) as error:
                last_error = error
            except APIStatusError as error:
                if error.status_code not in RETRYABLE_STATUS:
                    raise LLMError(_status_message(error)) from error
                last_error = error

            if attempt < MAX_ATTEMPTS:
                time.sleep(attempt)

        raise LLMError("Модель не ответила после нескольких попыток") from last_error

    def generate_image(self, prompt: str) -> str:
        """Рисует одну картинку и возвращает её как base64 без префикса data-url."""
        model = _image_model()
        last_error: Exception | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                response = self._client.images.generate(
                    model=model,
                    prompt=prompt,
                    timeout=120,
                    **_image_options(model),
                )
                image = _image_base64(response)
                if not image:
                    raise LLMError("Модель не вернула картинку")
                return image
            except LLMError as error:
                last_error = error
            except (APIConnectionError, APITimeoutError) as error:
                last_error = error
            except APIStatusError as error:
                if error.status_code not in RETRYABLE_STATUS:
                    raise LLMError(_status_message(error)) from error
                last_error = error

            if attempt < MAX_ATTEMPTS:
                time.sleep(attempt)

        raise LLMError("Картинка не получилась после нескольких попыток") from last_error


def _image_options(model: str) -> dict:
    """Flux принимает ступень размера и пропорции, остальные модели — пиксели."""
    if "flux" in model.lower():
        return {"size": "1K", "extra_body": {"aspect_ratio": "16:9"}}
    return {"size": "1024x1024"}


def _image_model() -> str:
    """Берёт IMAGE_MODEL из .env. Текстовую модель в этом поле не отправляет на рисование."""
    configured = os.getenv("IMAGE_MODEL", "").strip()
    if not configured:
        return DEFAULT_IMAGE_MODEL
    markers = ("image", "flux", "dall", "recraft", "seedream", "riverflow")
    if any(marker in configured.lower() for marker in markers):
        return configured
    return DEFAULT_IMAGE_MODEL


def _image_base64(response) -> str:
    data = getattr(response, "data", None) or []
    if not data:
        return ""
    encoded = getattr(data[0], "b64_json", None)
    return encoded.strip() if isinstance(encoded, str) else ""


def _status_message(error: APIStatusError) -> str:
    if error.status_code in {401, 403}:
        return "Прокси отклонил ключ API. Проверьте API_KEY в .env"
    if error.status_code == 402:
        return "На прокси не хватило средств для этого запроса. Текст письма сохранён."
    return f"Прокси вернул ошибку {error.status_code}"
