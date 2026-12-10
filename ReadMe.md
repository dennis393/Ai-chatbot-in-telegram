## Личный ИИ-бот в Telegram

Telegram-бот на aiogram, с долгой и короткой памятью. Общение происходит через polling, 
FastAPI используется только для управления async-подключением к БД.

## Возможности

- Обычный диалог с ИИ (через OpenRouter)
- Короткая память: последние 30 сообщений переписки хранятся в БД 
  и передаются модели как контекст
- Долгая память: команда `/remember_this` сохраняет факты, которые 
  подмешиваются в системный промпт на каждый запрос
- Доступ только у меня(проверка по Telegram ID)

## Стек

- Python 3.12, aiogram 3
- FastAPI + SQLAlchemy (async) — только для подключения к БД
- PostgreSQL
- OpenRouter API (через `openai` SDK)
- Alembic, 
- Docker, Docker Compose
## Структура БД

- `chat_history` — вся история переписки (role, content, created_at)
- `long_memory` — факты долгой памяти (category, fact, updated_at)

## Пример работы

Сообщение в Telegram -> бот -> запись в БД -> запрос к LLM с историей и долгосрочной памятью -> ответ пользователю. 

## Команды

 `/start` -  Приветствие, 
 `/remember_this <текст>` - Сохранить факт в долгую память, 
 `/clear` - очистка короткосрочной памяти(иначе говоря сброс диалога),
 `/memory` - выводит факты о пользователе которые хранятся в долгосрочной памяти,
 `/forget <Номер факта>` - удаляет факт по id, если факта под определенным id нет выведет сообщение, а не упадет на ошибке

## Переменные окружения 
(`.env`)

## Запуск через Docker(Работает)
`git clone https://github.com/dennis393/Ai-chatbot-in-telegram.git`,
`cd Ai-chatbot-in-telegram`,
`cp .env.example .env   # заполнить значения, DB_HOST=db`,
`docker compose up --build`

## Локально 
`pip install -r requirements.txt`,
Поднять PostgreSQL, прописать параметры в `.env`, применить миграции: `alembic upgrade head`,
Первый терминал: `uvicorn main:app`,
Второй терминал: `python tg_bot.py`

## Примеры работы(к сожалению бесплатные модели не умеют работать с фотографиями, в окружении Codespace у бота были проблемы с DNS до api.telegram.org.)
<img src="screenshots/start.jpg" width="300"> <img src="screenshots/ques.jpg" width="300"> <img src="screenshots/ques2.jpg" width="300"> <img src="screenshots/ques3.jpg" width="300"> <img src="screenshots/remember.jpg" width="300"> <img src="screenshots/fix_code1.jpg" width="300"> <img src="screenshots/fix_code2.jpg" width="300"> <img src="screenshots/fix_code3.jpg" width="300"> 
