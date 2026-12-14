# Итоговое домашнее задание: два микросервиса на FastAPI

## Структура

```
todo_service/       — ToDo-сервис (CRUD, SQLite)
shorturl_service/   — сервис сокращения URL (SQLite)
```

Каждый сервис — отдельное FastAPI-приложение. Документация доступна по адресу `/docs`.
База данных хранится в `/app/data` внутри контейнера (директория объявлена как `VOLUME`).

## Запуск локально (без Docker)

```bash
cd todo_service
pip install -r requirements.txt
# DATA_DIR — директория для файла SQLite, по умолчанию /app/data
DATA_DIR=./data uvicorn app.main:app --port 8000

cd shorturl_service
pip install -r requirements.txt
DATA_DIR=./data uvicorn app.main:app --port 8001
```

В Windows PowerShell вместо `DATA_DIR=./data` используйте:

```powershell
$env:DATA_DIR = ".\data"
uvicorn app.main:app --port 8000
```

## Docker

Создать именованные тома:

```bash
docker volume create todo_data
docker volume create shorturl_data
```

Собрать образы:

```bash
docker build -t todo-service ./todo_service
docker build -t shorturl-service ./shorturl_service
```

Запустить контейнеры:

```bash
docker run -d -p 8000:80 -v todo_data:/app/data todo-service
docker run -d -p 8001:80 -v shorturl_data:/app/data shorturl-service
```

## Проверка

ToDo (http://localhost:8000/docs):

```bash
curl -X POST http://localhost:8000/items -H "Content-Type: application/json" -d '{"title":"Test task","description":"desc"}'
curl http://localhost:8000/items
curl http://localhost:8000/items/1
curl -X PUT http://localhost:8000/items/1 -H "Content-Type: application/json" -d '{"completed":true}'
curl -X DELETE http://localhost:8000/items/1
```

Short URL (http://localhost:8001/docs):

```bash
curl -X POST http://localhost:8001/shorten -H "Content-Type: application/json" -d '{"url":"https://example.com"}'
curl -i http://localhost:8001/<short_id>
curl http://localhost:8001/stats/<short_id>
```

После перезапуска контейнера (`docker stop` / `docker start`) данные сохраняются благодаря томам.

## Публикация на Docker Hub

Образы опубликованы в Docker Hub:

- https://hub.docker.com/r/sdv91/todo-service
- https://hub.docker.com/r/sdv91/shorturl-service

Команды для повторной публикации:

```bash
docker login
docker build -t sdv91/todo-service:latest ./todo_service
docker build -t sdv91/shorturl-service:latest ./shorturl_service
docker push sdv91/todo-service:latest
docker push sdv91/shorturl-service:latest
```

Запуск опубликованных образов:

```bash
docker run -d -p 8000:80 -v todo_data:/app/data sdv91/todo-service:latest
docker run -d -p 8001:80 -v shorturl_data:/app/data sdv91/shorturl-service:latest
```

## Публикация на GitHub

```bash
git init
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<github_username>/<repo_name>.git
git push -u origin main
```
