# KP-мастер MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Владелец пишет "сделай КП Иванову: семга 500кг" → бот понимает, генерирует PDF, просит подтверждение, отправляет клиенту; плюс утренний дайджест в 06:00.

**Architecture:** Новая ветка `KP` в существующем intent-роутере `content.py`; новый AI-парсер по образцу `_ai_parse_price_update()`; КП-колбэки в отдельном `handlers/kp_auto.py`; APScheduler в `main.py` для дайджеста.

**Tech Stack:** Python 3.12, aiogram 3.17, aiosqlite, openai SDK via OpenRouter (claude-haiku-5-5), WeasyPrint, apscheduler>=3.10.

**Spec:** `C:\Users\User\.claude\plans\polymorphic-sparking-teapot-of-08c01364-2ef3-4871-9708-a9a1727287cf.md`

## Global Constraints

- Все AI-вызовы — через OpenRouter (`config.OPENROUTER_API_KEY`, `base_url="https://openrouter.ai/api/v1"`), модель `config.ROUTER_MODEL`
- DB — aiosqlite, raw SQL, context manager `get_db()` из `db/database.py`, `row_factory = aiosqlite.Row`
- Колбэки `kp_send:*` / `kp_cancel:*` — формат `"kp_send:{id}"` (строка с числом после двоеточия)
- КП никогда не отправляется без явного нажатия кнопки ✅ владельцем
- `price_vip` не включается в КП (уже обрабатывается `generate_kp_pdf`)
- Telegram username клиента вводится после нажатия ✅ (FSM-состояние)

## Review Focus

- **Товар не найден в каталоге:** бот сообщает конкретно какой товар не найден, не падает; остальные товары КП не теряются
- **LLM возвращает невалидный JSON:** `parse_kp_request` возвращает `None`, бот отвечает "не смог разобрать" без traceback
- **Клиент не найден по fuzzy-поиску:** выводит список предложений из каталога (или просит уточнить)
- **Callback `kp_send` вызван повторно (кнопка нажата дважды):** второй вызов безопасно игнорируется (статус уже `sent`)
- **APScheduler при пустом дайджесте:** если за 24ч нет заявок — дайджест всё равно отправляется с "Нет новых КП за сутки"

---

## File Map

| Файл | Действие | Ответственность |
|------|----------|-----------------|
| `tg-bot/db/database.py` | Modify | Добавить таблицу `inquiries` в `_SCHEMA` |
| `tg-bot/db/inquiries.py` | Create | CRUD для `inquiries`: save, update_status, get_since |
| `tg-bot/ai/kp_parser.py` | Create | LLM-парсер "кто хочет что" из свободного текста |
| `tg-bot/handlers/content.py` | Modify | Добавить ветку `KP` в `process_text_command()` |
| `tg-bot/handlers/kp_auto.py` | Create | Колбэки: `kp_send`, `kp_cancel`; FSM для получения username клиента |
| `tg-bot/agents/analyst.py` | Create | `send_morning_digest(bot)` — собрать и отправить дайджест |
| `tg-bot/main.py` | Modify | Добавить APScheduler + `kp_auto.router` |
| `tg-bot/requirements.txt` | Modify | Добавить `apscheduler>=3.10` |
| `tg-bot/tests/test_inquiries_db.py` | Create | Тесты CRUD inquiries |
| `tg-bot/tests/test_kp_parser.py` | Create | Тесты AI-парсера (mock LLM) |
| `tg-bot/tests/test_kp_auto_flow.py` | Create | Тесты flow: content.py KP-ветка + колбэки |

---

## Task 1: DB — таблица inquiries + CRUD

**Files:**
- Modify: `tg-bot/db/database.py` (добавить в `_SCHEMA`)
- Create: `tg-bot/db/inquiries.py`
- Test: `tg-bot/tests/test_inquiries_db.py`

**Interfaces:**
- Produces:
  - `save_inquiry(db, source, client_name, request_text, items_json, kp_path) -> int` (возвращает `id`)
  - `update_inquiry_status(db, inquiry_id: int, status: str, sent_at: str | None = None) -> None`
  - `get_inquiries_since(db, since_iso: str) -> list[aiosqlite.Row]`

- [ ] **Step 1: Написать failing тест для `save_inquiry`**

```python
# tests/test_inquiries_db.py
import pytest
import json

@pytest.mark.asyncio
async def test_save_inquiry_returns_id(db):
    from db.inquiries import save_inquiry
    items = json.dumps([{"name": "Сёмга", "qty": 500}])
    inquiry_id = await save_inquiry(db, "owner", "Иванов", "семга 500кг", items, "/tmp/kp.pdf")
    assert isinstance(inquiry_id, int)
    assert inquiry_id > 0

@pytest.mark.asyncio
async def test_inquiry_default_status_is_draft(db):
    from db.inquiries import save_inquiry
    inquiry_id = await save_inquiry(db, "owner", "Петров", "горбуша", "[]", None)
    async with db.execute("SELECT status FROM inquiries WHERE id=?", (inquiry_id,)) as cur:
        row = await cur.fetchone()
    assert row["status"] == "draft"
```

- [ ] **Step 2: Запустить, убедиться что FAIL**

```bash
cd tg-bot && pytest tests/test_inquiries_db.py -v
```
Expected: `ImportError` или `OperationalError: no such table: inquiries`

- [ ] **Step 3: Добавить таблицу `inquiries` в `_SCHEMA` в `db/database.py`**

После блока `client_dialogs`:
```sql
CREATE TABLE IF NOT EXISTS inquiries (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    source       TEXT    DEFAULT 'owner',
    client_name  TEXT    NOT NULL,
    request_text TEXT,
    items_json   TEXT,
    kp_path      TEXT,
    status       TEXT    DEFAULT 'draft',
    created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
    sent_at      DATETIME
);
```

- [ ] **Step 4: Создать `tg-bot/db/inquiries.py`**

Три async-функции, raw SQL через `aiosqlite.Connection`:
- `save_inquiry(db, source, client_name, request_text, items_json, kp_path) -> int` — INSERT + `lastrowid`
- `update_inquiry_status(db, inquiry_id, status, sent_at=None) -> None` — UPDATE
- `get_inquiries_since(db, since_iso) -> list` — SELECT WHERE `created_at >= ?`

- [ ] **Step 5: Запустить тесты, убедиться PASS**

```bash
pytest tests/test_inquiries_db.py -v
```
Expected: 2 PASS

- [ ] **Step 6: Написать тест для `update_inquiry_status` и `get_inquiries_since`**

```python
@pytest.mark.asyncio
async def test_update_status_to_sent(db):
    from db.inquiries import save_inquiry, update_inquiry_status
    iid = await save_inquiry(db, "owner", "Сидоров", "", "[]", None)
    await update_inquiry_status(db, iid, "sent", "2026-12-01T07:00:00")
    async with db.execute("SELECT status, sent_at FROM inquiries WHERE id=?", (iid,)) as cur:
        row = await cur.fetchone()
    assert row["status"] == "sent"
    assert row["sent_at"] == "2026-12-01T07:00:00"

@pytest.mark.asyncio
async def test_get_inquiries_since_filters_by_date(db):
    from db.inquiries import save_inquiry, get_inquiries_since
    await save_inquiry(db, "owner", "Иванов", "", "[]", None)
    rows = await get_inquiries_since(db, "2020-01-01T00:00:00")
    assert len(rows) == 1
    rows_empty = await get_inquiries_since(db, "2030-01-01T00:00:00")
    assert len(rows_empty) == 0
```

- [ ] **Step 7: Запустить все тесты — PASS**

```bash
pytest tests/test_inquiries_db.py -v
```

- [ ] **Step 8: Коммит**

```bash
git add tg-bot/db/database.py tg-bot/db/inquiries.py tg-bot/tests/test_inquiries_db.py
git commit -m "feat(db): add inquiries table and CRUD"
```

---

## Task 2: AI-парсер КП-запросов

**Files:**
- Create: `tg-bot/ai/kp_parser.py`
- Test: `tg-bot/tests/test_kp_parser.py`

**Interfaces:**
- Consumes: `config.OPENROUTER_API_KEY`, `config.ROUTER_MODEL`
- Produces:
  - `parse_kp_request(text: str, catalog_names: list[str]) -> dict | None`
  - Возвращает `{"client_name": str, "items": [{"product": str, "qty": float | None, "unit": str | None}]}` или `None` при ошибке

- [ ] **Step 1: Написать failing тест (с mock LLM)**

```python
# tests/test_kp_parser.py
import pytest
from unittest.mock import patch, AsyncMock

CATALOG = ["Сёмга с/м", "Горбуша с/м", "Икра лососевая"]

@pytest.mark.asyncio
async def test_parse_kp_request_basic():
    from ai.kp_parser import parse_kp_request
    mock_response = '{"client_name": "Иванов", "items": [{"product": "Сёмга с/м", "qty": 500, "unit": "кг"}]}'

    with patch("ai.kp_parser._ai_client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(
            return_value=type("R", (), {"choices": [
                type("C", (), {"message": type("M", (), {"content": mock_response})()})()
            ]})()
        )
        result = await parse_kp_request("Иванов хочет 500кг семги", CATALOG)

    assert result is not None
    assert result["client_name"] == "Иванов"
    assert len(result["items"]) == 1
    assert result["items"][0]["product"] == "Сёмга с/м"

@pytest.mark.asyncio
async def test_parse_kp_request_invalid_json_returns_none():
    from ai.kp_parser import parse_kp_request
    with patch("ai.kp_parser._ai_client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(
            return_value=type("R", (), {"choices": [
                type("C", (), {"message": type("M", (), {"content": "не json"})()})()
            ]})()
        )
        result = await parse_kp_request("что-то непонятное", CATALOG)
    assert result is None
```

- [ ] **Step 2: Запустить, убедиться FAIL**

```bash
pytest tests/test_kp_parser.py -v
```

- [ ] **Step 3: Создать `tg-bot/ai/kp_parser.py`**

Структура идентична `handlers/price.py::_ai_parse_price_update()`:
- `_ai_client = AsyncOpenAI(api_key=config.OPENROUTER_API_KEY, base_url="https://openrouter.ai/api/v1")`
- `async def parse_kp_request(text, catalog_names) -> dict | None`
- Промпт: "Извлеки из текста имя клиента и список товаров. Сопоставь с каталогом. Верни JSON: `{\"client_name\": \"...\", \"items\": [{\"product\": \"точное из каталога\", \"qty\": число|null, \"unit\": \"кг\"|null}]}`. Только JSON, без пояснений."
- `temperature=0, max_tokens=300`
- Парсинг: strip markdown-фенс ` ```json ` → `json.loads` → вернуть dict или `None` при `JSONDecodeError`/`Exception`

- [ ] **Step 4: Запустить тесты — PASS**

```bash
pytest tests/test_kp_parser.py -v
```

- [ ] **Step 5: Коммит**

```bash
git add tg-bot/ai/kp_parser.py tg-bot/tests/test_kp_parser.py
git commit -m "feat(ai): add KP request natural language parser"
```

---

## Task 3: KP-ветка в content.py + колбэки kp_auto.py

**Files:**
- Modify: `tg-bot/handlers/content.py` (добавить elif `KP` в `process_text_command`)
- Create: `tg-bot/handlers/kp_auto.py`
- Test: `tg-bot/tests/test_kp_auto_flow.py`

**Interfaces:**
- Consumes:
  - `parse_kp_request(text, catalog_names) -> dict | None` из `ai/kp_parser.py`
  - `find_product_fuzzy(db, name) -> Row | None` из `db/catalog.py`
  - `generate_kp_pdf(client_name, items, settings) -> bytes` из `pdf/kp_generator.py`
  - `save_inquiry(db, ...) -> int` из `db/inquiries.py`
  - `update_inquiry_status(db, id, status, sent_at) -> None` из `db/inquiries.py`
- Produces:
  - Inline-кнопки с `callback_data`: `"kp_send:{inquiry_id}"`, `"kp_cancel:{inquiry_id}"`
  - FSM-состояние `KpSendStates.waiting_client_username`

- [ ] **Step 1: Написать failing тест для KP-ветки**

```python
# tests/test_kp_auto_flow.py
import pytest
from unittest.mock import patch, AsyncMock, MagicMock

@pytest.mark.asyncio
async def test_kp_intent_calls_parser(message_factory):
    from handlers.content import process_text_command
    msg = message_factory("сделай КП Иванову горбуша 200кг")
    state = AsyncMock()
    state.get_data = AsyncMock(return_value={})

    with patch("handlers.content.detect_intent", return_value="KP"), \
         patch("handlers.content.parse_kp_request", return_value=None) as mock_parse, \
         patch("handlers.content.get_db"):
        await process_text_command(msg, state, msg.text)

    mock_parse.assert_called_once()

@pytest.mark.asyncio
async def test_kp_parser_returns_none_shows_error(message_factory):
    from handlers.content import process_text_command
    msg = message_factory("кп что-то непонятное")
    state = AsyncMock()
    state.get_data = AsyncMock(return_value={})

    with patch("handlers.content.detect_intent", return_value="KP"), \
         patch("handlers.content.parse_kp_request", return_value=None), \
         patch("handlers.content.get_db"):
        await process_text_command(msg, state, msg.text)

    msg.answer.assert_called_once()
    assert "не смог" in msg.answer.call_args[0][0].lower() or "укажите" in msg.answer.call_args[0][0].lower()
```

- [ ] **Step 2: Запустить — FAIL**

```bash
pytest tests/test_kp_auto_flow.py::test_kp_intent_calls_parser -v
```

- [ ] **Step 3: Добавить ветку `elif intent == "KP":` в `process_text_command()` в `content.py`**

Логика:
1. `async with get_db() as db:` → `get_public_catalog(db)` → `catalog_names = [p["name"] for p in products]`
2. `parsed = await parse_kp_request(text, catalog_names)`
3. Если `parsed is None` → `message.answer("Не смог разобрать запрос. Укажите: «КП для [клиент]: [товары]»")` и return
4. Fuzzy-поиск каждого товара из `parsed["items"]` через `find_product_fuzzy(db, item["product"])`
5. Если товар не найден → `message.answer(f"Товар «{item['product']}» не найден в каталоге.")` и return
6. `pdf_bytes = generate_kp_pdf(parsed["client_name"], found_items, settings)` в `run_in_executor` (WeasyPrint синхронный)
7. `inquiry_id = await save_inquiry(db, "owner", parsed["client_name"], text, json.dumps(parsed["items"]), None)`
8. `message.answer_document(BufferedInputFile(pdf_bytes, f"kp_{inquiry_id}.pdf"), caption=..., reply_markup=_kp_approve_keyboard(inquiry_id))`

Вспомогательная функция `_kp_approve_keyboard(inquiry_id: int) -> InlineKeyboardMarkup` в `content.py`:
```python
InlineKeyboardMarkup(inline_keyboard=[[
    InlineKeyboardButton(text="✅ Отправить", callback_data=f"kp_send:{inquiry_id}"),
    InlineKeyboardButton(text="❌ Отменить", callback_data=f"kp_cancel:{inquiry_id}"),
]])
```

Импорты добавить в `content.py`: `BufferedInputFile`, `parse_kp_request`, `save_inquiry`, `generate_kp_pdf`, `json`, `asyncio`, `config`.

- [ ] **Step 4: Запустить тесты — PASS**

```bash
pytest tests/test_kp_auto_flow.py -v
```

- [ ] **Step 5: Создать `tg-bot/handlers/kp_auto.py`**

```python
class KpSendStates(StatesGroup):
    waiting_client_username = State()

@router.callback_query(F.data.startswith("kp_send:"))
async def handle_kp_send(callback: CallbackQuery, state: FSMContext):
    inquiry_id = int(callback.data.split(":")[1])
    await state.update_data(kp_inquiry_id=inquiry_id)
    await state.set_state(KpSendStates.waiting_client_username)
    await callback.message.answer("Введите Telegram @username или ID клиента:")
    await callback.answer()

@router.message(KpSendStates.waiting_client_username)
async def handle_kp_send_username(message: Message, state: FSMContext):
    data = await state.get_data()
    inquiry_id = data.get("kp_inquiry_id")
    username_or_id = message.text.strip()
    # Получить PDF из БД по inquiry_id, отправить клиенту
    # update_inquiry_status(db, inquiry_id, "sent", now_iso)
    # Уведомить владельца

@router.callback_query(F.data.startswith("kp_cancel:"))
async def handle_kp_cancel(callback: CallbackQuery):
    inquiry_id = int(callback.data.split(":")[1])
    async with get_db() as db:
        await update_inquiry_status(db, inquiry_id, "cancelled")
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("КП отменено.")
```

**Примечание:** `handle_kp_send_username` сохраняет PDF в `kp_path` при создании либо регенерирует из БД. Если PDF-байты не сохранены — регенерировать вызовом `generate_kp_pdf` с данными из `inquiries.items_json` + каталога.

- [ ] **Step 6: Написать тест для `kp_cancel` колбэка**

```python
@pytest.mark.asyncio
async def test_kp_cancel_updates_status(db):
    from db.inquiries import save_inquiry, get_inquiries_since
    iid = await save_inquiry(db, "owner", "Тест", "", "[]", None)
    # Simulate cancel handler updating status
    from db.inquiries import update_inquiry_status
    await update_inquiry_status(db, iid, "cancelled")
    async with db.execute("SELECT status FROM inquiries WHERE id=?", (iid,)) as cur:
        row = await cur.fetchone()
    assert row["status"] == "cancelled"
```

- [ ] **Step 7: Запустить все тесты — PASS**

```bash
pytest tests/ -v
```

- [ ] **Step 8: Коммит**

```bash
git add tg-bot/handlers/content.py tg-bot/handlers/kp_auto.py tg-bot/tests/test_kp_auto_flow.py
git commit -m "feat(handlers): natural language KP generation with approve flow"
```

---

## Task 4: Утренний дайджест + APScheduler

**Files:**
- Create: `tg-bot/agents/__init__.py` (пустой)
- Create: `tg-bot/agents/analyst.py`
- Modify: `tg-bot/main.py`
- Modify: `tg-bot/requirements.txt`

**Interfaces:**
- Consumes:
  - `get_inquiries_since(db, since_iso) -> list` из `db/inquiries.py`
  - `config.ALLOWED_USER_ID: int`
  - `Bot.send_message(chat_id, text)`
- Produces:
  - `async def send_morning_digest(bot: Bot) -> None`

- [ ] **Step 1: Добавить `apscheduler>=3.10` в `requirements.txt`**

- [ ] **Step 2: Написать failing тест**

```python
# tests/test_analyst.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

@pytest.mark.asyncio
async def test_digest_sent_when_no_inquiries():
    from agents.analyst import send_morning_digest
    bot = MagicMock()
    bot.send_message = AsyncMock()
    with patch("agents.analyst.get_db"), \
         patch("agents.analyst.get_inquiries_since", return_value=[]):
        await send_morning_digest(bot)
    bot.send_message.assert_called_once()
    text = bot.send_message.call_args[1]["text"] or bot.send_message.call_args[0][1]
    assert "нет" in text.lower() or "0" in text

@pytest.mark.asyncio
async def test_digest_shows_inquiry_count():
    from agents.analyst import send_morning_digest
    bot = MagicMock()
    bot.send_message = AsyncMock()
    mock_rows = [
        {"client_name": "Иванов", "status": "sent"},
        {"client_name": "Петров", "status": "draft"},
    ]
    with patch("agents.analyst.get_db"), \
         patch("agents.analyst.get_inquiries_since", return_value=mock_rows):
        await send_morning_digest(bot)
    text = bot.send_message.call_args[1].get("text") or bot.send_message.call_args[0][1]
    assert "2" in text or "Иванов" in text
```

- [ ] **Step 3: Запустить — FAIL**

```bash
pytest tests/test_analyst.py -v
```

- [ ] **Step 4: Создать `tg-bot/agents/__init__.py`** (пустой файл)

- [ ] **Step 5: Создать `tg-bot/agents/analyst.py`**

```python
from datetime import datetime, timedelta
from aiogram import Bot
import config
from db.database import get_db
from db.inquiries import get_inquiries_since

async def send_morning_digest(bot: Bot) -> None:
    since = (datetime.now() - timedelta(hours=24)).isoformat()
    async with get_db() as db:
        rows = await get_inquiries_since(db, since)

    total = len(rows)
    sent = sum(1 for r in rows if r["status"] == "sent")
    draft = total - sent

    if total == 0:
        text = "📊 <b>Дайджест</b>\nНет новых КП за сутки."
    else:
        lines = [f"📊 <b>Дайджест за {datetime.now().strftime('%d.%m.%Y')}</b>\n"]
        lines.append(f"КП создано: {total} | Отправлено: {sent} | Черновиков: {draft}\n")
        for r in rows:
            icon = "✅" if r["status"] == "sent" else "📝"
            lines.append(f"{icon} {r['client_name']}")
        text = "\n".join(lines)

    await bot.send_message(chat_id=config.ALLOWED_USER_ID, text=text, parse_mode="HTML")
```

- [ ] **Step 6: Запустить тесты — PASS**

```bash
pytest tests/test_analyst.py -v
```

- [ ] **Step 7: Обновить `tg-bot/main.py`** — добавить APScheduler и `kp_auto.router`

```python
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from agents.analyst import send_morning_digest
from handlers import kp_auto
# ...
dp.include_router(kp_auto.router)   # после kp.router
# ...
scheduler = AsyncIOScheduler(timezone="Asia/Vladivostok")
scheduler.add_job(send_morning_digest, "cron", hour=6, minute=0, args=[bot])
scheduler.start()
asyncio.create_task(run_max_dialog_loop(bot))
```

- [ ] **Step 8: Запустить полный набор тестов**

```bash
pytest tests/ -v
```
Expected: все PASS

- [ ] **Step 9: Коммит**

```bash
git add tg-bot/agents/ tg-bot/main.py tg-bot/requirements.txt tg-bot/tests/test_analyst.py
git commit -m "feat(agents): morning digest + APScheduler"
```

---

## Финальная проверка (ручной тест)

- [ ] `cd tg-bot && pip install -r requirements.txt && python main.py`
- [ ] Написать боту: `"сделай КП для Иванова: семга 500кг и горбуша 200кг"`
- [ ] Убедиться: бот присылает PDF + кнопки ✅ / ❌
- [ ] Нажать ❌ → "КП отменено"
- [ ] Написать ещё раз → нажать ✅ → ввести `@testuser` → PDF отправлен
- [ ] Написать `/kp ресторан Якорь: горбуша` — убедиться, что старая команда работает
- [ ] Запустить `pytest tests/ -v` — все зелёные
