import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram import Bot

import config
from db.database import get_db
from db.inquiries import get_inquiries_since

logger = logging.getLogger(__name__)

_VL_TZ = ZoneInfo("Asia/Vladivostok")


async def send_morning_digest(bot: Bot) -> None:
    """Send the owner a daily summary of KPs created and sent in the last 24 hours."""
    since = (datetime.now(tz=_VL_TZ) - timedelta(hours=24)).isoformat(timespec="seconds")

    async with get_db() as db:
        rows = await get_inquiries_since(db, since)

    total = len(rows)
    sent = [r for r in rows if r["status"] == "sent"]
    draft = [r for r in rows if r["status"] == "draft"]

    lines = [f"📊 <b>Дайджест КП за 24 часа</b> (на {datetime.now(tz=_VL_TZ).strftime('%d.%m.%Y %H:%M')})"]
    lines.append(f"\n📄 Всего КП: <b>{total}</b>")
    lines.append(f"✅ Отправлено: <b>{len(sent)}</b>")
    lines.append(f"📝 Черновиков: <b>{len(draft)}</b>")

    if sent:
        lines.append("\n<b>Отправленные:</b>")
        for r in sent:
            lines.append(f"  • {r['client_name']}")

    if draft:
        lines.append("\n<b>Не отправлены (черновики):</b>")
        for r in draft:
            lines.append(f"  • {r['client_name']}")

    if total == 0:
        lines.append("\nКП за сутки не создавалось.")

    text = "\n".join(lines)
    await bot.send_message(config.ALLOWED_USER_ID, text=text)
