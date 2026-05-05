# AI Chat Bot

Telegram-бот с ИИ-ассистентом. Поддерживает любые OpenAI-совместимые API (freetheai.xyz, OpenRouter и др.).

## Возможности

### Чат с ИИ
- Диалог с Claude Sonnet — отвечает на вопросы, помогает с текстами, кодом
- Контекст диалога — помнит предыдущие сообщения (до 20)
- 5 ролей ИИ — ассистент, программист, копирайтер, переводчик, учитель

### Команды
- `/start` — запуск бота
- `/reset` — сбросить контекст диалога
- `/role [имя]` — сменить роль ИИ
- `/mystats` — личная статистика
- `/admin` — панель администратора

### Система лимитов
- Дневной лимит сообщений для обычных пользователей (по умолчанию 50)
- Админы — без лимита
- Админ может выдать лимит любому пользователю через inline-кнопки

### Админ-панель (inline-кнопки)
- **Пользователи** — список всех юзеров с расходом
- **Выдать лимит** — +50 / +100 сообщений пользователю
- **Статистика** — общая статистика бота

## Установка

```bash
git clone https://github.com/bbbbshka/ai-chat-bot.git
cd ai-chat-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env  # заполни BOT_TOKEN, API_KEY, ADMIN_IDS
```

## Запуск

```bash
source .venv/bin/activate
python run.py
```

### Фоновый запуск (systemd)

```bash
sudo nano /etc/systemd/system/ai-bot.service
```

```ini
[Unit]
Description=AI Chat Bot
After=network.target

[Service]
User=root
WorkingDirectory=/root/ai-chat-bot
ExecStart=/root/ai-chat-bot/.venv/bin/python run.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable ai-bot
sudo systemctl start ai-bot
```

## Переменные окружения

| Переменная | Обязательная | Описание |
|---|---|---|
| `BOT_TOKEN` | Да | Токен Telegram бота |
| `API_KEY` | Да | API-ключ провайдера |
| `ADMIN_IDS` | Да | Telegram ID администраторов |
| `API_BASE_URL` | Нет | URL API (https://api.freetheai.xyz/v1) |
| `MODEL_NAME` | Нет | Модель (cat/claude-4-6-sonnet) |
| `DEFAULT_DAILY_LIMIT` | Нет | Дневной лимит сообщений (50) |
| `MAX_CONTEXT_MESSAGES` | Нет | Макс. сообщений в контексте (20) |
| `SYSTEM_PROMPT` | Нет | Системный промпт для ИИ |
| `DB_PATH` | Нет | Путь к БД (data/ai_bot.db) |

## Роли ИИ

| Роль | Описание |
|---|---|
| `assistant` | Универсальный ассистент (по умолчанию) |
| `programmer` | Помощник по коду и архитектуре |
| `copywriter` | Тексты для соцсетей и рекламы |
| `translator` | Перевод между языками |
| `teacher` | Объясняет сложное простым языком |
