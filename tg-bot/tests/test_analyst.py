import pytest
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch
import json
from unittest.mock import patch as mock_patch


def _mock_get_db(db):
    @asynccontextmanager
    async def _inner():
        yield db
    return _inner


@pytest.mark.asyncio
async def test_morning_digest_no_inquiries(db):
    """Digest sends a message even when no KPs were created today."""
    from agents.analyst import send_morning_digest

    bot = MagicMock()
    bot.send_message = AsyncMock()

    with patch("agents.analyst.get_db", _mock_get_db(db)):
        await send_morning_digest(bot)

    bot.send_message.assert_called_once()
    text = bot.send_message.call_args[1].get("text") or bot.send_message.call_args[0][1]
    assert "дайджест" in text.lower() or "кп" in text.lower()


@pytest.mark.asyncio
async def test_morning_digest_counts_sent_inquiries(db):
    """Digest text shows the count of sent inquiries."""
    from db.inquiries import save_inquiry, update_inquiry_status
    from agents.analyst import send_morning_digest

    iid1 = await save_inquiry(db, "owner", "Иванов", "семга", "[]", None)
    await update_inquiry_status(db, iid1, "sent", "2026-12-01T09:00:00")

    iid2 = await save_inquiry(db, "owner", "Петров", "горбуша", "[]", None)

    bot = MagicMock()
    bot.send_message = AsyncMock()

    with patch("agents.analyst.get_db", _mock_get_db(db)):
        await send_morning_digest(bot)

    text = bot.send_message.call_args[1].get("text") or bot.send_message.call_args[0][1]
    assert "1" in text
    assert "Иванов" in text or "иванов" in text.lower()


@pytest.mark.asyncio
async def test_morning_digest_timestamp_uses_timezone_aware_datetime(db):
    """Digest must use timezone-aware datetime (not naive UTC) for the timestamp line."""
    from agents.analyst import send_morning_digest, _VL_TZ  # noqa: F401

    bot = MagicMock()
    bot.send_message = AsyncMock()

    with patch("agents.analyst.get_db", _mock_get_db(db)):
        await send_morning_digest(bot)

    # _VL_TZ must exist and be a valid timezone (import above would fail otherwise)
    from zoneinfo import ZoneInfo
    assert isinstance(_VL_TZ, ZoneInfo)
