# @lexavlbot — AI-ассистент оптовика морепродуктов

Telegram-бот для владельца оптовой торговли морепродуктами (Дальний Восток). Работает 24/7: генерирует посты, прайсы и коммерческие предложения, отвечает клиентам в Max, публикует в каналы — всё с одобрения владельца.

Один пользователь. Никакой авторегистрации, никаких сторонних аккаунтов.

---

## Что умеет бот

| Команда / фраза | Что происходит |
|----------------|---------------|
| `напиши пост про горбушу` | Генерирует пост с ценой из каталога, показывает превью, ждёт "Опубликовать" |
| `прайс` | Показывает актуальный прайс-лист, предлагает опубликовать или поправить цены |
| `сделай КП Иванову: семга 500кг` | Генерирует PDF-коммерческое предложение, ждёт подтверждения отправки |
| `/kp ресторан Якорь: горбуша, икра` | То же самое через команду |
| `/catalog` | Открывает Mini App для управления каталогом |
| `/start` | Приветствие + кнопка каталога |

**Max-платформа:** бот автоматически отвечает клиентам в Max (ВКонтакте) через AI, через 5 минут отправляет ответ, уведомляет владельца.

**Утренний дайджест** (06:00): что сделано за сутки, сколько КП отправлено, что ждёт решения.

---

## Запуск

### Требования

- Python 3.12+
- WeasyPrint (требует системные зависимости — см. ниже)
- VPS или локальная машина

### Системные зависимости для WeasyPrint (PDF)

**Ubuntu/Debian:**
```bash
apt-get install -y libpango-1.0-0 libpangoft2-1.0-0 libgdk-pixbuf2.0-0 libffi-dev shared-mime-info
```

**Windows:** установить [GTK3 Runtime](https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer/releases)

### Установка и запуск

```bash
cd tg-bot
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Заполнить .env — см. секцию "Переменные окружения"

python main.py
```

### Деплой на VPS

```bash
scp -r tg-bot/ user@server:/opt/lexavlbot/
ssh user@server
cd /opt/lexavlbot
pip install -r requirements.txt
screen -S bot python main.py
```

---

## Переменные окружения

Все настройки в `tg-bot/.env`. Шаблон: `.env.example`.

| Переменная | Обязательна | Описание |
|-----------|------------|---------|
| `TELEGRAM_BOT_TOKEN` | ✅ | Токен бота от @BotFather |
| `OPENROUTER_API_KEY` | ✅ | API-ключ OpenRouter (openrouter.ai) |
| `ALLOWED_USER_ID` | ✅ | Ваш Telegram user ID (только вы управляете ботом) |
| `CONTENT_MODEL` | — | Модель для постов (default: deepseek/deepseek-chat) |
| `DIALOG_MODEL` | — | Модель для диалогов с клиентами (default: claude-haiku-5-5) |
| `ROUTER_MODEL` | — | Модель для классификации намерений (default: claude-haiku-5-5) |
| `TELEGRAM_CHANNEL_ID` | — | ID/username вашего Telegram-канала |
| `MAX_CONTENT_BOT_TOKEN` | — | Токен Max-бота для публикаций |
| `MAX_CONTENT_CHANNEL_ID` | — | ID канала в Max |
| `MAX_DIALOG_BOT_TOKEN` | — | Токен Max-бота для диалогов с клиентами |
| `GROQ_API_KEY` | — | Ключ Groq для голосового ввода (Whisper) |
| `MANAGER_CONTACT` | — | Telegram-юзернейм менеджера (@username) |
| `MINI_APP_URL` | — | URL задеплоенного tg-app (для кнопки в боте) |

---

## Telegram Mini App (каталог)

Папка `tg-app/` — статичный клиентский каталог. Работает как WebApp в Telegram.

Деплой: залить `tg-app/` на любой статичный хостинг (Vercel, GitHub Pages, Nginx).

Данные каталога и контакты — в `tg-app/js/data.js`.

---

## Тесты

```bash
cd tg-bot
pytest tests/ -v
```

---

## Структура проекта

```
tg-bot/              # Telegram-бот (Python)
tg-app/              # Telegram Mini App (HTML/JS, статика)
docs/                # Планы и спецификации
```
