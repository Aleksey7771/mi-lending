import json
import logging

from openai import AsyncOpenAI

import config

logger = logging.getLogger(__name__)

_ai_client = AsyncOpenAI(
    api_key=config.OPENROUTER_API_KEY,
    base_url="https://openrouter.ai/api/v1",
)


async def parse_kp_request(text: str, catalog_names: list[str]) -> dict | None:
    """Extract client name and product list from free-form text.

    Returns {"client_name": str, "items": [{"product": str, "qty": float|None, "unit": str|None}]}
    or None on failure.
    """
    names_hint = ", ".join(catalog_names) if catalog_names else ""
    prompt = (
        f'Текст запроса: "{text}"\n\n'
        f"Товары в каталоге: {names_hint}\n\n"
        "Извлеки имя клиента и список товаров. Сопоставь с каталогом (учитывай падежи и опечатки). "
        'Верни ТОЛЬКО JSON без пояснений:\n'
        '{"client_name": "...", "items": [{"product": "точное название из каталога", "qty": число|null, "unit": "кг"|null}]}'
    )

    try:
        response = await _ai_client.chat.completions.create(
            model=config.ROUTER_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=300,
        )
        raw = response.choices[0].message.content.strip()
        # Strip markdown fences if present
        if raw.startswith("```"):
            raw = raw.split("```", 2)[1]
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()
        return json.loads(raw)
    except Exception as e:
        logger.warning("kp_parser failed: %s", e)
        return None
