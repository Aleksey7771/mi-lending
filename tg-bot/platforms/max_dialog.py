import logging

import httpx

import config

logger = logging.getLogger(__name__)
_MAX_API_BASE = "https://botapi.max.ru"


def _headers() -> dict:
    return {"Authorization": config.MAX_DIALOG_BOT_TOKEN}


async def get_updates(offset: int = 0) -> list[dict]:
    url = f"{_MAX_API_BASE}/updates?offset={offset}&limit=100&timeout=5"
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, headers=_headers(), timeout=10)
        if resp.status_code != 200:
            logger.error("Max dialog get_updates %s: %s", resp.status_code, resp.text)
            return []
        return resp.json().get("updates", [])
    except Exception as e:
        logger.error("Max dialog get_updates failed: %s", e)
        return []


async def send_message(user_id: str, text: str) -> bool:
    url = f"{_MAX_API_BASE}/messages"
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                url,
                params={"user_id": int(user_id)},
                json={"text": text},
                headers=_headers(),
                timeout=10,
            )
        if resp.status_code != 200:
            logger.error("Max dialog send_message %s: %s", resp.status_code, resp.text)
            return False
        return True
    except Exception as e:
        logger.error("Max dialog send_message failed: %s", e)
        return False
