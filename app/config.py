import os
from pathlib import Path

from dotenv import load_dotenv


def load_env(path: Path | None = None) -> None:
    """Загружает переменные из .env через dotenv, не затирая уже заданные.

    В контейнере файл может отсутствовать: тогда достаточно переменных,
    которые Docker Compose уже положил в окружение.
    """
    if path is not None:
        candidates = [path]
    else:
        app_dir = Path(__file__).resolve().parent
        project_root = app_dir.parent
        candidates = [Path.cwd() / ".env", project_root / ".env"]

    for env_path in candidates:
        if env_path.is_file():
            load_dotenv(env_path, override=False)
            return

    if os.getenv("BASE_URL") and os.getenv("API_KEY"):
        return

    raise FileNotFoundError(
        "Не найден файл .env и не заданы BASE_URL и API_KEY"
    )
