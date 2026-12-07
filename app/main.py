from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.logging_setup import setup_logging
from app.routers.article import router as article_router
from app.routers.email import router as email_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    setup_logging()
    yield


app = FastAPI(title="Email Writer", lifespan=lifespan)
app.include_router(article_router)
app.include_router(email_router)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict:
    return {"message": "Email Writer API работает"}


@app.get("/health")
def health() -> dict:
    return {"status": "healthy"}
