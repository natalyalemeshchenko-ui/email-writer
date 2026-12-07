from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from email_writer.agent import run, split_email
from email_writer.fetcher import ArticleFetchError
from email_writer.images import create_header_image
from email_writer.openai_module import LLMError
from app.logging_setup import get_logger

router = APIRouter()
logger = get_logger()


class EmailRequest(BaseModel):
    url: str


class EmailResponse(BaseModel):
    url: str
    subject: str
    body: str
    text: str


@router.post("/email", response_model=EmailResponse)
def write_email(payload: EmailRequest) -> EmailResponse:
    url = payload.url.strip()
    logger.info("Составляем письмо: %s", url)
    try:
        text = run(url)
    except (ArticleFetchError, LLMError) as error:
        logger.warning("Письмо не собралось: %s — %s", url, error)
        raise HTTPException(status_code=400, detail=str(error)) from error
    subject, body = split_email(text)
    logger.info("Письмо готово: %s", subject)
    return EmailResponse(url=url, subject=subject, body=body, text=text)


class ImageRequest(BaseModel):
    subject: str
    body: str


class ImageResponse(BaseModel):
    image: str


@router.post("/image", response_model=ImageResponse)
def draw_image(payload: ImageRequest) -> ImageResponse:
    subject = payload.subject.strip()
    body = payload.body.strip()
    if not subject or not body:
        raise HTTPException(status_code=400, detail="Для картинки нужно готовое письмо")
    logger.info("Рисуем иллюстрацию: %s", subject)
    try:
        image = create_header_image(subject, body)
    except LLMError as error:
        logger.warning("Иллюстрация не получилась: %s — %s", subject, error)
        raise HTTPException(status_code=400, detail=str(error)) from error
    logger.info("Иллюстрация готова: %s", subject)
    return ImageResponse(image=image)
