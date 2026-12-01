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
