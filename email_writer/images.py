"""Иллюстрация для шапки письма: сцена по тексту, затем одна картинка."""

from email_writer.openai_module import LLMError, OpenAIClient

SCENE_SYSTEM = """По готовому письму опиши одну иллюстрацию для шапки рассылки.
Одним предложением на английском: кто или что в кадре, какое действие, какая обстановка.
Без текста на изображении, без логотипов и без требований к стилю.
В ответе — только описание сцены."""

IMAGE_PROMPT = """Create a single editorial illustration for an email newsletter header.
Scene: {scene}
Style: clean, modern, friendly business illustration, soft light.
No text, no letters, no logos, no watermarks."""


def create_header_image(subject: str, body: str) -> str:
    """Возвращает data-url картинки для шапки письма."""
    letter = f"Тема: {subject.strip()}\n\n{body.strip()}"
    client = OpenAIClient.from_env()
    scene = _scene_line(
        client.complete(letter, system_prompt=SCENE_SYSTEM, max_tokens=200)
    )
    encoded = client.generate_image(IMAGE_PROMPT.format(scene=scene))
    return f"data:image/png;base64,{encoded}"


def _scene_line(raw: str) -> str:
    text = " ".join(raw.split()).strip().strip('"').strip("'")
    if not text:
        raise LLMError("Модель не описала сцену для картинки")
    return text[:500]
