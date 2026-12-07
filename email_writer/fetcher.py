"""Загрузка текста статьи по URL."""

import ipaddress
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import quote, urlparse, urlsplit, urlunsplit

import trafilatura
from bs4 import BeautifulSoup

DOWNLOAD_LIMIT = 2_000_000
TEXT_LIMIT = 12_000
MIN_TEXT_LENGTH = 80


class ArticleFetchError(Exception):
    """Ссылку не скачали или из страницы не получилось достать статью."""


@dataclass(frozen=True)
class Article:
    url: str
    title: str
    text: str


def fetch_article(url: str) -> Article:
    """Скачивает страницу и возвращает заголовок и основной текст."""
    clean_url = _public_http_url(url)
    html = _download(_request_url(clean_url))
    title, text = _extract(html, clean_url)
    if len(text) < MIN_TEXT_LENGTH:
        raise ArticleFetchError(
            "Не удалось извлечь текст статьи. "
            "Страница может быть закрыта или собрана скриптом."
        )
    return Article(url=clean_url, title=title, text=text[:TEXT_LIMIT])


def _public_http_url(url: str) -> str:
    parsed = urlparse(url.strip())
    host = parsed.hostname
    if parsed.scheme not in {"http", "https"} or not host:
        raise ArticleFetchError("Нужна ссылка, которая начинается с http:// или https://")

    if host.lower() == "localhost":
        raise ArticleFetchError("Эта ссылка не ведёт на статью")

    try:
        addresses = socket.getaddrinfo(host, None)
    except socket.gaierror as error:
        raise ArticleFetchError("Не удалось найти сайт по этой ссылке") from error

    for info in addresses:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ArticleFetchError("Эта ссылка не ведёт на статью")

    return url.strip()


def _request_url(url: str) -> str:
    """Кодирует путь и параметры: urllib на Windows не принимает кириллицу в адресе."""
    parts = urlsplit(url)
    path = quote(parts.path, safe="/%")
    query = quote(parts.query, safe="=&%+")
    return urlunsplit((parts.scheme, parts.netloc, path, query, ""))


def _download(url: str) -> str:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "ru,en;q=0.9",
        },
    )
    # Системный прокси Windows (socks) стандартная библиотека не использует.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(request, timeout=20) as response:
            raw = response.read(DOWNLOAD_LIMIT)
            charset = response.headers.get_content_charset() or "utf-8"
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise ArticleFetchError(f"Не удалось скачать страницу: {error}") from error

    if not raw:
        raise ArticleFetchError("Сайт вернул пустой ответ")
    return raw.decode(charset, errors="replace")


def _extract(html: str, url: str) -> tuple[str, str]:
    text = trafilatura.extract(
        html,
        url=url,
        include_comments=False,
        include_tables=False,
        favor_precision=True,
        deduplicate=True,
    )
    metadata = trafilatura.extract_metadata(html, default_url=url)
    title = metadata.title.strip() if metadata is not None and metadata.title else ""

    if not text:
        title, text = _extract_with_soup(html, title)

    return _normalize(title), _normalize(text or "")


def _extract_with_soup(html: str, title: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    if not title and soup.title and soup.title.string:
        title = soup.title.string
    for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "aside", "form"]):
        tag.decompose()
    node = soup.find("article") or soup.find("main") or soup.body
    raw = node.get_text(separator="\n") if node else ""
    return title, raw


def _normalize(value: str) -> str:
    lines = [line.strip() for line in value.splitlines()]
    return "\n".join(line for line in lines if line)
