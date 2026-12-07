# Генератор текста для email-рассылки

По ссылке на статью агент пишет готовое письмо на русском: тему, приветствие, 2–4 абзаца и один призыв к действию. Письмо никуда не отправляется. Иллюстрацию к письму можно запросить отдельной кнопкой.

Рабочая страница: [http://185.229.65.90:8080/](http://185.229.65.90:8080/)

<img width="1176" height="647" alt="image" src="https://github.com/user-attachments/assets/0cccaf11-31eb-4574-9dce-2e4ed28e3f35" />



## Что делает агент

Функция `run(url)` в `email_writer/agent.py` скачивает статью и возвращает текст письма. Первая строка — тема, дальше пустая строка и само письмо.

```python
from email_writer.agent import run

print(run("https://docs.python.org/3/tutorial/appetite.html"))
```

Призыв к действию берётся из смысла статьи: прочитать материал, оставить заявку, записаться или присоединиться к событию. Ссылка на статью попадает в письмо только если призыв именно про чтение.

Запросы к модели идут через OpenAI-совместимый прокси. При обрыве сети и ответах 408, 409, 429, 500, 502, 503, 504 клиент повторяет вызов до трёх раз. Ошибки ключа и нехватки средств не повторяются.

Нужен Python 3.10 или новее: в коде используются аннотации вроде `list[str]` и `str | None`.

## Запуск страницы

1. Скопируйте `EnvExample` в `.env` и впишите свои значения. Файл `.env` в репозиторий не входит.
2. Установите зависимости и запустите API:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --reload-dir app --reload-dir email_writer
```

3. В другом окне запустите страницу:

```bash
cd frontend
npm install
npm run dev
```

Страница откроется на [http://localhost:5173/](http://localhost:5173/). Поле принимает адрес статьи. «Составить письмо» пишет текст. «Создать картинку» рисует одну иллюстрацию. «Перегенерировать» по той же ссылке обновляет текст и оставляет картинку, кнопка "Перегенерировать картинку" обновляет картинку к текущему тексту. Новая ссылка сбрасывает и текст, и картинку.

<img width="670" height="937" alt="image" src="https://github.com/user-attachments/assets/a5e38928-348c-4483-be4b-f4e2eb47267d" />


Значения из `.env` читает `load_env` в `app/config.py`. Если переменные уже заданы в окружении, файл не обязателен.

| Переменная | Зачем |
|---|---|
| `BASE_URL` | Адрес прокси, например `https://api.proxyapi.ru/v1` |
| `API_KEY` | Ключ прокси |
| `TEXT_MODEL` | Модель текста, по умолчанию `openai/gpt-4o-mini` |
| `IMAGE_MODEL` | Модель иллюстрации, по умолчанию `black-forest-labs/flux-3-image-klein` |
| `LOGTAIL_SOURCE_TOKEN` | Токен источника Better Stack. Без него логи пишутся только в консоль |
| `LOGTAIL_HOST` | Ingesting host того же источника |

## Состав проекта

- `email_writer/agent.py` — `run(url)` и сборка письма
- `email_writer/openai_module.py` — клиент модели и повторы запросов
- `email_writer/fetcher.py` — скачивание и очистка статьи
- `email_writer/images.py` — иллюстрация к письму
- `app/` — API: `/email`, `/image`, `/article`, `/health`
- `frontend/` — страница
- `requirements.txt` — зависимости Python
- `EnvExample` — образец переменных без секретов
- `docker-compose.yml` — локальные контейнеры
- `docker-compose.server.yml` и `update-containers.sh` — запуск на сервере из образов Docker Hub

Образы: `natalyalemeshchenko/email-backend` и `natalyalemeshchenko/email-frontend`.
