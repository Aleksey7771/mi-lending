import pytest
from unittest.mock import patch, AsyncMock

CATALOG = ["Сёмга с/м", "Горбуша с/м", "Икра лососевая"]


def _mock_llm(content: str):
    return type("R", (), {"choices": [
        type("C", (), {"message": type("M", (), {"content": content})()})()
    ]})()


@pytest.mark.asyncio
async def test_parse_kp_request_basic():
    from ai.kp_parser import parse_kp_request
    mock_resp = '{"client_name": "Иванов", "items": [{"product": "Сёмга с/м", "qty": 500, "unit": "кг"}]}'

    with patch("ai.kp_parser._ai_client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(return_value=_mock_llm(mock_resp))
        result = await parse_kp_request("Иванов хочет 500кг семги", CATALOG)

    assert result is not None
    assert result["client_name"] == "Иванов"
    assert len(result["items"]) == 1
    assert result["items"][0]["product"] == "Сёмга с/м"
    assert result["items"][0]["qty"] == 500


@pytest.mark.asyncio
async def test_parse_kp_request_invalid_json_returns_none():
    from ai.kp_parser import parse_kp_request
    with patch("ai.kp_parser._ai_client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(return_value=_mock_llm("не json совсем"))
        result = await parse_kp_request("что-то непонятное", CATALOG)
    assert result is None


@pytest.mark.asyncio
async def test_parse_kp_request_strips_markdown_fence():
    from ai.kp_parser import parse_kp_request
    wrapped = '```json\n{"client_name": "Петров", "items": []}\n```'
    with patch("ai.kp_parser._ai_client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(return_value=_mock_llm(wrapped))
        result = await parse_kp_request("кп для петрова", CATALOG)
    assert result is not None
    assert result["client_name"] == "Петров"
