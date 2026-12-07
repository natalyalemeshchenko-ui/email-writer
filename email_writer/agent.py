"""Агент: по ссылке на статью составляет текст email-рассылки."""

import re

from email_writer.fetcher import fetch_article
from email_writer.openai_module import LLMError, OpenAIClient

EMAIL_SYSTEM = """Ты — опытный email-маркетолог. По тексту статьи составь готовую email-рассылку на русском языке.

Требования к письму:
- Структура: тема → приветствие → тело (2–4 абзаца) → призыв к действию (CTA).
- Стиль: дружелюбный, но деловой; без канцелярита и «воды».
- Тело пересказывает ключевые идеи статьи и не копирует её дословно.
- Не добавляй факты, цифры и цитаты, которых нет в статье.
- CTA — конкретный и мотивирующий, одно действие по смыслу статьи: прочитать материал, оставить заявку, записаться, присоединиться к событию или другое уместное действие.
- Ссылку на статью ставь только если призыв именно про чтение. Адрес пиши обычным текстом, без markdown.
- Единственный призыв — последний абзац. До него только пересказ статьи.
- Без markdown, списков и служебных пометок.

Формат ответа:
- Первая строка — тема письма, без слова «Тема».
- Дальше пустая строка и само письмо: приветствие, тело, CTA.
- Ничего после письма не пиши."""

EMAIL_USER = """Статья: {title}
Адрес статьи, если призыв про чтение: {url}

Текст статьи:
{text}"""


def run(url: str) -> str:
    """Скачивает статью и возвращает готовый текст письма."""
    article = fetch_article(url)
    title = article.title or "Без заголовка"
    client = OpenAIClient.from_env()
    raw = client.complete(
        EMAIL_USER.format(title=title, url=article.url, text=article.text),
        system_prompt=EMAIL_SYSTEM,
        max_tokens=1200,
    )
    return clean_email(raw)


def clean_email(raw: str) -> str:
    """Убирает обёртку markdown, подпись «Тема:» и повторяющиеся строки."""
    text = raw.strip()
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r"\2", text)
    fence = re.search(r"```(?:\w+)?\s*(.*?)```", text, flags=re.DOTALL)
    if fence:
        text = fence.group(1).strip()

    lines = [line.rstrip() for line in text.splitlines()]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if lines:
        lines[0] = re.sub(
            r"^(тема|subject)\s*:\s*",
            "",
            lines[0].strip(),
            flags=re.IGNORECASE,
        )

    cleaned: list[str] = []
    previous: str | None = None
    blank = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if blank or not cleaned:
                continue
            cleaned.append("")
            previous = None
            blank = True
            continue
        if stripped == previous:
            continue
        cleaned.append(stripped)
        previous = stripped
        blank = False

    letter = "\n".join(cleaned).strip()
    if not letter:
        raise LLMError("Модель вернула пустое письмо")
    return letter


def split_email(text: str) -> tuple[str, str]:
    """Делит ответ модели на тему (первая строка) и тело письма."""
    subject, _, body = text.partition("\n")
    return subject.strip(), body.strip()
