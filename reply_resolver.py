from __future__ import annotations

import asyncio
import inspect
import time
from collections.abc import Iterable, Mapping
from typing import Any


class ReplyPayloadResolver:
    def __init__(
        self,
        *,
        ttl_seconds: float = 7200,
        max_entries: int = 512,
        request_timeout: float = 3.0,
    ) -> None:
        self._ttl_seconds = ttl_seconds
        self._max_entries = max_entries
        self._request_timeout = request_timeout
        self._cache: dict[str, tuple[float, Any]] = {}

    def remember(self, message_id: Any, payload: Any) -> None:
        key = _message_id_key(message_id)
        if not key or payload is None:
            return
        self._prune()
        self._cache[key] = (time.monotonic(), payload)
        while len(self._cache) > self._max_entries:
            oldest = next(iter(self._cache))
            self._cache.pop(oldest, None)

    async def resolve(self, event: Any, components: Iterable[Any] | None) -> tuple[Any, ...]:
        message_ids = reply_message_ids(components)
        if not message_ids:
            return ()

        call_action = _resolve_call_action(event)
        payloads: list[Any] = []
        for message_id in message_ids:
            cached = self._get_cached(message_id)
            if cached is not None:
                payloads.append(cached)
                continue
            if call_action is None:
                continue

            payload = await self._fetch(call_action, message_id)
            if payload is not None:
                self.remember(message_id, payload)
                payloads.append(payload)
        return tuple(payloads)

    async def _fetch(self, call_action: Any, message_id: str) -> Any:
        values: list[str | int] = [message_id]
        if message_id.isdigit():
            values.insert(0, int(message_id))

        for value in values:
            try:
                result = call_action(action="get_msg", message_id=value)
                if inspect.isawaitable(result):
                    result = await asyncio.wait_for(
                        result,
                        timeout=self._request_timeout,
                    )
                payload = _unwrap_action_response(result)
                if payload is not None:
                    return payload
            except Exception:
                continue
        return None

    def _get_cached(self, message_id: str) -> Any:
        self._prune()
        cached = self._cache.get(message_id)
        return cached[1] if cached is not None else None

    def _prune(self) -> None:
        cutoff = time.monotonic() - self._ttl_seconds
        expired = [key for key, (timestamp, _) in self._cache.items() if timestamp < cutoff]
        for key in expired:
            self._cache.pop(key, None)


def reply_message_ids(components: Iterable[Any] | None) -> tuple[str, ...]:
    if components is None:
        return ()
    try:
        iterator = iter(components)
    except TypeError:
        return ()

    result: list[str] = []
    seen: set[str] = set()
    for component in iterator:
        component_type = _read_field(component, "type")
        if not isinstance(component_type, str) or not component_type:
            component_type = component.__class__.__name__
        if _normalize_type(component_type) not in {"reply", "quote"}:
            continue
        key = _message_id_key(_read_field(component, "id"))
        if key and key not in seen:
            result.append(key)
            seen.add(key)
    return tuple(result)


def _resolve_call_action(event: Any) -> Any:
    bot = getattr(event, "bot", None)
    direct = getattr(bot, "call_action", None)
    if callable(direct):
        return direct
    api = getattr(bot, "api", None)
    nested = getattr(api, "call_action", None)
    return nested if callable(nested) else None


def _unwrap_action_response(result: Any) -> Any:
    if not isinstance(result, Mapping):
        return None
    data = result.get("data")
    return data if isinstance(data, Mapping) else result


def _message_id_key(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def _read_field(value: Any, name: str) -> Any:
    if isinstance(value, Mapping):
        return value.get(name)
    return getattr(value, name, None)


def _normalize_type(value: str) -> str:
    return "".join(char for char in value.casefold() if char.isalnum() or char == "_")
