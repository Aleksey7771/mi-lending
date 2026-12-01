import asyncio
import logging
from datetime import datetime, timedelta, timezone

from db.catalog import get_public_catalog
from db.database import get_db
from db.dialogs import get_pending_auto_send, mark_sent, save_dialog
from ai.dialog import generate_dialog_response
from handlers.dialog_notification import notify_owner
from platforms.max_dialog import get_updates, send_message

logger = logging.getLogger(__name__)
AUTO_SEND_DELAY_SECONDS = 300


async def run_one_cycle(bot, marker: int) -> int:
    updates = await get_updates(marker)
    new_marker = marker
    for update in updates:
        try:
            logger.debug("MAX update raw: %s", update)
            update_type = update.get("update_type", "")
            if update_type != "message_created":
                ts = update.get("timestamp", 0)
                if ts > new_marker:
                    new_marker = ts
                continue
            msg = update.get("message", {})
            text = msg.get("body", {}).get("text", "").strip()
            sender = msg.get("sender", {})
            # sender.user_id is the user to reply to
            client_id = str(sender.get("user_id", ""))
            client_name = sender.get("name", "Клиент")
            ts = update.get("timestamp", 0)
            if ts > new_marker:
                new_marker = ts
            if not text or not client_id:
                continue
            async with get_db() as db:
                catalog = await get_public_catalog(db)
            settings = {}
            response = await generate_dialog_response(text, catalog, settings)
            auto_send_at = (datetime.now(timezone.utc) + timedelta(seconds=AUTO_SEND_DELAY_SECONDS)).isoformat()
            async with get_db() as db:
                dialog_id = await save_dialog(db, "max", client_id, client_name, text, response, auto_send_at)
            await notify_owner(bot, dialog_id, client_name, text, response)
        except Exception as e:
            logger.error("Dialog loop error on update: %s", e, exc_info=True)
    async with get_db() as db:
        pending = await get_pending_auto_send(db)
    for row in pending:
        try:
            ok = await send_message(row["client_id"], row["bot_response"])
            async with get_db() as db:
                if ok:
                    await mark_sent(db, row["id"])
                else:
                    logger.error("Auto-send failed for dialog %s", row["id"])
        except Exception as e:
            logger.error("Auto-send error for dialog %s: %s", row["id"], e)
    return new_marker


async def run_max_dialog_loop(bot) -> None:
    marker = 0


    while True:
        marker = await run_one_cycle(bot, marker)
        await asyncio.sleep(2)
