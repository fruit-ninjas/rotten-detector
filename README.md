![Магнит — компьютерное зрение при приёмке товара](assets/readme-header.svg)

# Разработка системы для оценки состояния и обнаружения дефектов продукции с помощью моделей компьютерного зрения

Делаем систему машинного зрения для приёмки товара в торговой сети «Магнит». По фотографиям обращения она должна распознать продукцию, найти видимые признаки повреждения или порчи и решить, признавать ли товар браком.

Руководитель: Цуриков Виталий.

Команда:
- Иванов Никита
- Саватеев Андрей
- Полянский Вячеслав

Как это должно работать: сотрудник магазина фотографирует этикетку, палету и продукцию. Система смотрит снимки одного обращения вместе. Если уверенность в оценке не ниже порога, она сама принимает решение о браке и списании. Если уверенность ниже порога, обращение уходит операционисту департамента качества. Порог пока не определён.

Подробная постановка задачи: [docs/reports/checkpoint-1-task.md](docs/reports/checkpoint-1-task.md).

## Чекпойнт 1. Постановка задачи

Зафиксировали целевой процесс приёмки, роли магазина, системы и операциониста, правила оценки видимых дефектов и план работ.

Подробности: [docs/reports/checkpoint-1-task.md](docs/reports/checkpoint-1-task.md).

## Чекпойнт 2. EDA

Разобрали фотографии восьми продуктов, проверили повторы по MD5 и pHash и собрали 17 классов: вид продукта вместе с состоянием либо класс «остальное».

Требования: [docs/requirements/checkpoint-2-eda.md](docs/requirements/checkpoint-2-eda.md). Отчёт: [docs/reports/checkpoint-2-eda.md](docs/reports/checkpoint-2-eda.md).

## Чекпойнт 3. Baseline

Сравнили VGG11-BN, ResNet18 и AlexNet. Главная метрика — macro-F1. На тесте лучший F1 у VGG11-BN — 0.749, у ResNet18 — 0.739, у AlexNet — 0.687. Для дальнейшей работы перспективнее ResNet: метрики близки к VGG, а параметров заметно меньше.

Требования: [docs/requirements/checkpoint-3-baseline.md](docs/requirements/checkpoint-3-baseline.md). Отчёт: [docs/reports/checkpoint-3-baseline.md](docs/reports/checkpoint-3-baseline.md).

## Чекпойнт 4. Сервис FastAPI

Делаем сервис распознавания фото: предсказание, история в Postgres, список моделей, JWT для удаления истории и запуск через Docker Compose. Иванов делает каркас, модель и миграцию, Саватеев — историю, Полянский — авторизацию и сборку.

Требования: [docs/requirements/checkpoint-4-fastapi.md](docs/requirements/checkpoint-4-fastapi.md). Отчёт: [docs/reports/checkpoint-4-fastapi.md](docs/reports/checkpoint-4-fastapi.md).

## Запуск

Команды ниже выполняются из каталога `rotten-detector`.

Нужны docker-compose, [`uv`](https://docs.astral.sh/uv/) и Python 3.12 или новее.

```bash
make setup
make db
make migrate-up
make serve
```

`make setup` ставит зависимости и копирует `.env.example` в `.env`, если файла ещё нет. Существующий `.env` не перезаписывается.

`make db` поднимает Postgres в Docker Compose и ждёт, пока база станет healthy. Если порт `5432` уже занят, контейнер не стартует.

`make migrate-up` накатывает все миграции Alembic и берёт `DATABASE_URL` из окружения или из `.env`. `make migrate-down` откатывает последнюю ревизию. `make migrate-create MSG="..."` создаёт новую ревизию через autogenerate.

`make serve` запускает API на `http://127.0.0.1:8000`. Документация: `http://127.0.0.1:8000/docs`. Первый старт скачивает веса с Hugging Face, поэтому нужен интернет.

Проверка:

```bash
curl http://127.0.0.1:8000/models
```

Получение JWT-токена (логин и пароль берутся из `ADMIN_USERNAME`/`ADMIN_PASSWORD` или `VIEWER_USERNAME`/`VIEWER_PASSWORD` в `.env`):

```bash
curl -X POST http://127.0.0.1:8000/auth/token \
  -H "Content-Type: application/json" \
  -d '{"login": "<username>", "password": "<password>"}'
```

Ответ содержит токен: `{"access_token": "...", "token_type": "bearer"}`.

`/forward` и очистка истории доступны только администратору — запросы с токеном:

```bash
curl -X POST http://127.0.0.1:8000/forward \
  -H "Authorization: Bearer <access_token>" \
  -F "file=@/path/to/photo.jpg"

curl -X DELETE http://127.0.0.1:8000/history \
  -H "Authorization: Bearer <access_token>"
```

Read-only эндпоинты (`/history`, `/stats`, `/models`, `/info`, `/health`) работают без токена.

### Запуск всего сервиса через Docker Compose

Альтернатива ручному запуску: база, миграции и API поднимаются одной командой. Логин/пароли и `JWT_SECRET` берутся из `.env`.

```bash
cp .env.example .env   # при необходимости заполнить ADMIN_PASSWORD, VIEWER_PASSWORD, JWT_SECRET
make api               # то же, что docker compose up -d --build --wait api
```

Порядок сервисов: `db` (Postgres) → `migrate` (Alembic, завершится после наката) → `api` (uvicorn на `http://127.0.0.1:8000`). Веса модели кэшируются в томе `hf-cache`, поэтому скачиваются только при первом старте.

Проверка и остановка:

```bash
curl http://127.0.0.1:8000/health
docker compose down    # volumes сохраняются
```

Линтинг и проверка типов:

```bash
make lint
```

Тесты:

```bash
make test
```

`make test` запускает pytest и Postgres не требует.

Список команд: `make help`.

### CI в GitHub Actions

Workflow `.github/workflows/ci.yml` на любой ветке и на pull request параллельно гоняет `make lint` и `make test`, затем собирает Docker-образ. В GHCR образ уходит только с `main` и с git tag версии:

- push в `main` публикует `latest` и тег коммита
- git tag версии публикует Docker tag с этой версией

```text
ghcr.io/fruit-ninjas/rotten-detector:<commit-sha>
ghcr.io/fruit-ninjas/rotten-detector:latest
ghcr.io/fruit-ninjas/rotten-detector:0.1.0
ghcr.io/fruit-ninjas/rotten-detector:v0.1.0
```

Образ публикуется в GitHub Container Registry через `GITHUB_TOKEN`, отдельные секреты Docker Hub не нужны.
