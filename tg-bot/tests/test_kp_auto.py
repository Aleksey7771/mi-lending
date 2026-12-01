import pytest
from contextlib import asynccontextmanager
from unittest.mock import MagicMock, AsyncMock, patch, call


def _mock_get_db(db):
    @asynccontextmanager
    async def _inner():
        yield db
    return _inner


@pytest.mark.asyncio
async def test_kp_cancel_updates_status(db):
    """kp_cancel callback sets inquiry status to 'cancelled'."""
    from db.inquiries import save_inquiry
    from handlers.kp_auto import handle_kp_cancel

    iid = await save_inquiry(db, "owner", "Тестов", "семга", "[]", None)

    callback = MagicMock()
    callback.data = f"kp_cancel:{iid}"
    callback.message = AsyncMock()
    callback.answer = AsyncMock()

    with patch("handlers.kp_auto.get_db", _mock_get_db(db)):
        await handle_kp_cancel(callback)

    async with db.execute("SELECT status FROM inquiries WHERE id=?", (iid,)) as cur:
        row = await cur.fetchone()
    assert row["status"] == "cancelled"
    callback.answer.assert_called_once_with("Отменено.")


@pytest.mark.asyncio
async def test_kp_send_updates_status(db):
    """kp_send callback sets inquiry status to 'sent' with sent_at timestamp."""
    from db.inquiries import save_inquiry
    from handlers.kp_auto import handle_kp_send

    iid = await save_inquiry(db, "owner", "Тестов", "семга", "[]", None)

    callback = MagicMock()
    callback.data = f"kp_send:{iid}"
    callback.message = AsyncMock()
    callback.answer = AsyncMock()

    with patch("handlers.kp_auto.get_db", _mock_get_db(db)):
        await handle_kp_send(callback)

    async with db.execute("SELECT status, sent_at FROM inquiries WHERE id=?", (iid,)) as cur:
        row = await cur.fetchone()
    assert row["status"] == "sent"
    assert row["sent_at"] is not None


@pytest.mark.asyncio
async def test_kp_confirm_keyboard_has_send_and_cancel():
    """_kp_confirm_keyboard returns markup with kp_send and kp_cancel buttons."""
    from handlers.kp_auto import _kp_confirm_keyboard

    kb = _kp_confirm_keyboard(42)
    buttons = [btn for row in kb.inline_keyboard for btn in row]
    cb_datas = [btn.callback_data for btn in buttons]
    assert "kp_send:42" in cb_datas
    assert "kp_cancel:42" in cb_datas


@pytest.mark.asyncio
async def test_missing_product_key_does_not_add_wrong_product(db):
    """Item without 'product' key must NOT silently match a catalog entry via find_product_fuzzy('')."""
    from db.catalog import add_product
    from handlers.kp_auto import handle_kp_intent

    await add_product(db, "Сёмга с/м", "рыба", 500.0, 400.0)

    # LLM returned an item with no "product" key
    parsed = {"client_name": "Тестов", "items": [{"qty": 100, "unit": "кг"}]}
    message = AsyncMock()

    with patch("handlers.kp_auto.get_db", _mock_get_db(db)), \
         patch("handlers.kp_auto.parse_kp_request", AsyncMock(return_value=parsed)):
        await handle_kp_intent(message, "кп тестов")

    # Must send a text error, NOT a document
    message.answer_document.assert_not_called()
    message.answer.assert_called_once()
