import asyncio
import json
import logging
from datetime import datetime

from aiogram import F, Router
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

import config
from ai.kp_parser import parse_kp_request
from db.catalog import find_product_fuzzy, get_public_catalog
from db.database import get_db
from db.inquiries import save_inquiry, update_inquiry_status
from pdf.kp_generator import generate_kp_pdf

logger = logging.getLogger(__name__)

router = Router()


def _kp_confirm_keyboard(inquiry_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✅ Отправить клиенту",
                callback_data=f"kp_send:{inquiry_id}",
            ),
            InlineKeyboardButton(
                text="❌ Отменить",
                callback_data=f"kp_cancel:{inquiry_id}",
            ),
        ],
    ])


async def handle_kp_intent(message: Message, text: str) -> None:
    """Called from content.py when intent == 'KP'."""
    async with get_db() as db:
        products = await get_public_catalog(db)

    catalog_names = [p["name"] for p in products]
    parsed = await parse_kp_request(text, catalog_names)

    if parsed is None:
        await message.answer(
            "Не удалось разобрать запрос КП. Попробуйте формат:\n"
            "<code>сделай КП Иванову: семга 500кг, горбуша 200кг</code>"
        )
        return

    client_name = parsed.get("client_name", "Клиент")
    raw_items = parsed.get("items", [])

    found_items: list[dict] = []
    not_found: list[str] = []
    async with get_db() as db:
        for item in raw_items:
            raw_name = item.get("product", "").strip()
            if not raw_name:
                not_found.append("(без названия)")
                continue
            product = await find_product_fuzzy(db, raw_name)
            if product:
                entry = dict(product)
                entry["qty"] = item.get("qty")
                entry["unit"] = item.get("unit") or product.get("unit", "кг")
                found_items.append(entry)
            else:
                not_found.append(raw_name)

    if not found_items:
        not_found_str = ", ".join(not_found) if not_found else "неизвестно"
        await message.answer(
            f"Ни один товар не найден в каталоге.\n"
            f"Не найдено: {not_found_str}\n"
            "Проверьте каталог командой /catalog."
        )
        return

    settings = {
        "company_name": getattr(config, "COMPANY_NAME", ""),
        "manager_contact": config.MANAGER_CONTACT,
        "delivery_zones": getattr(config, "DELIVERY_ZONES", "уточняйте у менеджера"),
    }

    try:
        loop = asyncio.get_running_loop()
        pdf_bytes = await loop.run_in_executor(
            None, generate_kp_pdf, client_name, found_items, settings
        )
    except Exception as e:
        logger.error("KP PDF generation failed: %s", e)
        await message.answer("Ошибка при создании КП. Попробуйте ещё раз.")
        return

    items_json = json.dumps(found_items, ensure_ascii=False)
    async with get_db() as db:
        inquiry_id = await save_inquiry(db, "owner", client_name, text, items_json, None)

    warn = f"\n⚠️ Не найдено в каталоге: {', '.join(not_found)}" if not_found else ""
    filename = f"kp_{client_name[:20].replace(' ', '_')}.pdf"
    await message.answer_document(
        BufferedInputFile(pdf_bytes, filename=filename),
        caption=f"КП для: <b>{client_name}</b>{warn}",
        reply_markup=_kp_confirm_keyboard(inquiry_id),
    )


@router.callback_query(F.data.startswith("kp_send:"))
async def handle_kp_send(callback: CallbackQuery) -> None:
    inquiry_id = int(callback.data.split(":", 1)[1])
    sent_at = datetime.now().isoformat(timespec="seconds")
    async with get_db() as db:
        await update_inquiry_status(db, inquiry_id, "sent", sent_at)
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(f"✅ КП #{inquiry_id} отмечено как отправленное.")
    await callback.answer()


@router.callback_query(F.data.startswith("kp_cancel:"))
async def handle_kp_cancel(callback: CallbackQuery) -> None:
    inquiry_id = int(callback.data.split(":", 1)[1])
    async with get_db() as db:
        await update_inquiry_status(db, inquiry_id, "cancelled")
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Отменено.")
