# ARCHITECTURE.md — Архитектура @lexavlbot

## Схема системы

```
Владелец (Telegram)
  │
  ├─► @lexavlbot
  │     │
  │     ├─► middleware/owner.py ──► блокирует всех кроме ALLOWED_USER_ID
  │     │
  │     ├─► ai/router.py (Haiku, temp=0) ──► намерение: POST|KP|PRICE|CATALOG_*|STYLE|OTHER
  │     │
  │     ├─► handlers/content.py ──► POST, KP, PRICE, CATALOG
  │     │     └─► ai/generator.py (DeepSeek V3) ──► текст поста
  │     │     └─► ai/kp_parser.py (Haiku) ──► разбор КП-запроса
  │     │     └─► pdf/kp_generator.py (WeasyPrint) ──► PDF
  │     │
  │     ├─► handlers/price.py ──► прайс + AI-парсер голосовых правок
  │     ├─► handlers/kp.py ──► /kp команда (regex)
  │     ├─► handlers/catalog.py ──► CRUD каталога
  │     ├─► handlers/voice.py ──► голос → Groq Whisper → текст
  │     ├─► handlers/style.py ──► калибровка стиля
  │     └─► handlers/common.py ──► /start, /model, catchall AI

  │
  ├─► agents/analyst.py (APScheduler, 06:00) ──► утренний дайджест
  │
  └─► polling/max_dialog_loop.py (фоновый asyncio task)
        │
        ├─► platforms/max_dialog.py ──► получить/отправить сообщения Max
        ├─► ai/dialog.py (Haiku 5.5) ──► ответ клиенту из каталога
        └─► handlers/dialog_notification.py ──► уведомить владельца

Клиент (Max/ВКонтакте)
  └─► @lexav_chat_bot (Max) ──► ai/dialog.py ──► ответ + уведомление владельцу

Публикация
  ├─► platforms/telegram_channel.py ──► Telegram-канал
  └─► platforms/max_content.py ──► Max-канал
```

---

## База данных

**Тип:** SQLite (файл `lexavlbot.db`), async через `aiosqlite`.
**ORM:** нет — raw SQL, `aiosqlite.Row`.
**Инициализация:** `db/database.py::init_db()` — `CREATE TABLE IF NOT EXISTS`, идемпотентно.

| Таблица | Поля | Назначение |
|---------|------|------------|
| `products` | id, name, category, form, unit, price_retail, price_wholesale, price_vip, min_order_wholesale, volume_tiers, origin, description, photo_file_id, in_stock, seasonal_note | Каталог товаров |
| `settings` | key, value | Бизнес-настройки (доставка, реквизиты, менеджер) |
| `style_profile` | id, profile_json, updated_at | Текущий стиль контента (пересчитывается каждые 10 оценок) |
| `style_feedback` | id, post_text, post_type, rating, created_at | Оценки постов для обучения стилю |
| `client_dialogs` | id, platform, client_id, client_name, message, bot_response, escalated, sent, auto_send_at, cancelled, created_at | Диалоги с клиентами в Max |
| `inquiries` | id, source, client_name, request_text, items_json, kp_path, status, created_at, sent_at | Заявки на КП (draft → sent/cancelled) |

---

## AI-слой

Все AI-вызовы — через **OpenRouter** (`openrouter.ai/api/v1`), openai SDK как клиент.

| Компонент | Файл | Модель | Параметры | Задача |
|-----------|------|--------|-----------|--------|
| Роутер намерений | `ai/router.py` | `ROUTER_MODEL` (Haiku 5.5) | temp=0, max_tokens=10 | Классификация 9 намерений |
| КП-парсер | `ai/kp_parser.py` | `ROUTER_MODEL` | temp=0, max_tokens=300 | Извлечь клиент+товары из текста |
| Генератор постов | `ai/generator.py` | `CONTENT_MODEL` (DeepSeek V3) | varies | Текст поста с учётом стиля |
| Диалог с клиентом | `ai/dialog.py` | `DIALOG_MODEL` (Haiku 5.5) | — | Ответ из каталога, никогда не выдумывает цены |
| Парсер цен | `handlers/price.py` | `ROUTER_MODEL` | temp=0 | JSON: товар+тип+значение из голоса |
| Транскрипция | `ai/transcriber.py` | Groq Whisper | — | Голос → текст |

**Правило:** AI никогда не называет цену, которой нет в `products`. Данные только из БД.

---

## Поток обработки входящего сообщения

```
Сообщение от владельца
  │
  ▼
OwnerOnlyMiddleware ──► (не ALLOWED_USER_ID → drop)
  │
  ▼
Роутеры по приоритету:
  catalog.router   ← /catalog команды и FSM
  content.router   ← любой текст без "/"  →  detect_intent()  →  ...
  price.router     ← /price, PriceStates FSM
  kp.router        ← /kp команда
  style.router     ← /style, StyleStates FSM
  dialog_notification.router ← колбэки уведомлений Max
  voice.router     ← голосовые сообщения
  common.router    ← /start, /help, /model, catchall
```

---

## Telegram Mini App (tg-app)

**Тип:** статичный HTML/JS, нет бэкенда.
**Деплой:** любой статичный хостинг (Vercel, GitHub Pages, Nginx).
**Данные:** жёстко зашиты в `tg-app/js/data.js` — каталог и контакты обновляются вручную.
**Экраны:** Каталог → Прайс → Контакты → Товар (slide-in).

---

## Ключевые решения

| Решение | Причина |
|---------|---------|
| Один владелец (`OwnerOnlyMiddleware`) | Личный инструмент, не SaaS |
| SQLite вместо PostgreSQL | Один процесс, один пользователь; PostgreSQL — при 3+ агентах |
| Approve-first для КП и постов | Репутационный риск важнее удобства |
| DeepSeek V3 для текста | Лучший русский в нише, ~100x дешевле GPT-4o |
| OpenRouter вместо прямых API | Один ключ, легко менять модели |
| `price_vip` никогда в PDF | Защита VIP-ценообразования от клиентов |
