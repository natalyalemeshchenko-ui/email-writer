from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from email_writer.fetcher import ArticleFetchError, fetch_article

router = APIRouter()


class ArticleRequest(BaseModel):
    url: str


class ArticleResponse(BaseModel):
    url: str
    title: str
    text: str


@router.post("/article", response_model=ArticleResponse)
def read_article(body: ArticleRequest) -> ArticleResponse:
    try:
        article = fetch_article(body.url)
    except ArticleFetchError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    return ArticleResponse(url=article.url, title=article.title, text=article.text)
