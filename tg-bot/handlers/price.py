import json
import logging

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from openai import AsyncOpenAI

import config
from ai.transcriber import transcribe_voice
from db.catalog import find_product_fuzzy, get_public_catalog, update_product
from db.database import get_db
from platforms import max_content, telegram_channel

logger = logging.getLogger(__name__)

_ai_client = AsyncOpenAI(
    api_key=config.OPENROUTER_API_KEY,
    base_url="https://openrouter.ai/api/v1",
)

router = Router()


class PriceStates(StatesGroup):
    waiting_confirmation = State()
    waiting_correction = State()


def format_price_list(products: list[dict]) -> str:
    if not products:
        return "Каталог пуст — нет товаров в наличии."

    by_category: dict[str, list[dict]] = {}
    for p in products:
        cat = p.get("category", "другое")
        by_category.setdefault(cat, []).append(p)

    lines = ["<b>Актуальный прайс-лист:</b>\n"]
    for category, items in by_category.items():
        lines.append(f"\n<b>{category.upper()}</b>")
        for p in items:
            origin = p.get("origin", "")
            origin_str = f" ({origin})" if origin else ""
            retail = p.get("price_retail")
            wholesale = p.get("price_wholesale")
            unit = p.get("unit", "кг")
            retail_str = f"{retail:,.0f} ₽/{unit}" if retail else "—"
            wholesale_str = f"{wholesale:,.0f} ₽/{unit}" if wholesale else "—"
            lines.append(
                f"  {p['name']}{origin_str} — "
                f"опт: {wholesale_str} | розница: {retail_str}"
            )
    return "\n".join(lines)


async def _ai_parse_price_update(text: str, catalog_names: list[str] | None = None) -> list[dict] | None:
    """Извлекает из текста исправления цен. Возвращает list[dict] или None."""
    names_hint = ""
    if catalog_names:
        names_hint = f"\nТовары в каталоге: {', '.join(catalog_names)}\n"

    prompt = (
        "Ты помощник, который разбирает голосовые команды для исправления цен "
        "в прайс-листе оптовой торговли морепродуктами.\n"
        f'Текст (может быть с ошибками распознавания голоса): "{text}"\n'
        f"{names_hint}\n"
        "Сопоставь названия в тексте с товарами из каталога (учитывай опечатки и падежи).\n"
        "Ответь ТОЛЬКО JSON-массивом без пояснений:\n"
        '[{"product": "точное название из каталога", "type": "опт"|"розница", "value": число}, ...]\n\n'
        "Правила:\n"
        "- product: точное название из каталога (выбери наиболее похожее)\n"
        "- type: «опт» если оптовая, «розница» если розничная; если не указано — «опт»\n"
        "- value: только число (13 тысяч → 13000, 2 500 → 2500)\n"
        "- Если для товара сказано «нету», «нет», «закончилась» — ПРОПУСТИ этот товар (не включай в массив)\n"
        "- Если в тексте несколько товаров — верни несколько объектов\n"
        "- Включай только товары с конкретной ценой\n"
        "Если вообще не удаётся извлечь ни одной цены — ответь: null"
    )
    try:
        response = await _ai_client.chat.completions.create(
            model=config.ROUTER_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=600,
        )
        raw = (response.choices[0].message.content or "").strip()
        if not raw or raw.lower() == "null":
            return None
        raw = raw.strip("`").strip()
        if raw.startswith("json"):
            raw = raw[4:].strip()
        data = json.loads(raw)
        # Support both list and single dict
        items = data if isinstance(data, list) else [data]
        result = []
        for item in items:
            field = "price_retail" if item.get("type") == "розница" else "price_wholesale"
            result.append({
                "product": str(item.get("product", "")).strip(),
                "field": field,
                "value": float(item["value"]),
            })
        return result if result else None
    except Exception as e:
        logger.warning("AI price parse failed: %s", e)
        return None


def _confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Публикуем", callback_data="price_confirm"),
            InlineKeyboardButton(text="✏️ Исправлю цену", callback_data="price_edit"),
        ],
    ])


@router.message(Command("price"))
async def cmd_price(message: Message, state: FSMContext) -> None:
    async with get_db() as db:
        products = await get_public_catalog(db)

    text = format_price_list(products)
    await state.update_data(price_products=products)
    await state.set_state(PriceStates.waiting_confirmation)
    await message.answer(text + "\n\nЦены актуальны? Публикуем?",
                         reply_markup=_confirm_keyboard())


@router.callback_query(F.data == "price_confirm")
async def handle_price_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    products = data.get("price_products", [])
    price_text = format_price_list(products)

    bot = callback.bot
    tg_ok = await telegram_channel.publish_post(bot, price_text, photo_file_id=None)
    max_ok = await max_content.publish_post(price_text, photo_url=None)

    await state.clear()
    await callback.message.edit_reply_markup(reply_markup=None)

    parts = []
    if tg_ok:
        parts.append("Telegram")
    if max_ok:
        parts.append("Max")

    channels = " + ".join(parts) if parts else "нигде (ошибка публикации)"
    await callback.message.answer(f"✅ Прайс опубликован ({channels}).")
    await callback.answer()


@router.callback_query(F.data == "price_edit")
async def handle_price_edit(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(PriceStates.waiting_correction)
    await callback.message.answer(
        "Напишите или скажите голосом исправление, например: «горбуша на 480»"
    )
    await callback.answer()


@router.message(PriceStates.waiting_correction)
async def handle_price_correction(message: Message, state: FSMContext) -> None:
    if message.voice:
        await message.answer("🎤 Распознаю...")
        try:
            text = await transcribe_voice(message.bot, message.voice)
        except Exception:
            await message.answer("⚠️ Не удалось распознать голос. Попробуйте ещё раз.")
            return
        if not text:
            await message.answer("Ничего не распознано. Скажите чётче.")
            return
        await message.answer(f"🗣 «{text}»")
    else:
        text = (message.text or "").strip()

    async with get_db() as db:
        all_products = await get_public_catalog(db)
    catalog_names = [p["name"] for p in all_products]

    parsed = await _ai_parse_price_update(text, catalog_names)
    if parsed is None:
        await message.answer(
            "Не понял. Скажите или напишите, например:\n"
            "«горбуша опт 240» или «мойва 85 нерка розница 580»"
        )
        return

    updated_lines = []
    async with get_db() as db:
        for item in parsed:
            product = await find_product_fuzzy(db, item["product"])
            if product is None:
                await message.answer(f"⚠️ Товар «{item['product']}» не найден, пропускаю.")
                continue
            await update_product(db, product["name"], **{item["field"]: item["value"]})
            label = "розница" if item["field"] == "price_retail" else "опт"
            updated_lines.append(f"✅ {product['name']}: {label} → {item['value']:,.0f} ₽")
        products = await get_public_catalog(db)

    if not updated_lines:
        await message.answer("Ни одного товара не обновлено. Проверьте каталог (/catalog).")
        return

    await state.update_data(price_products=products)
    await state.set_state(PriceStates.waiting_confirmation)
    text_updated = format_price_list(products)
    await message.answer(
        "\n".join(updated_lines) + "\n\n"
        + text_updated + "\n\nЦены актуальны? Публикуем?",
        reply_markup=_confirm_keyboard(),
    )
