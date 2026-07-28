import asyncio

from astrbot_plugin_message_authenticity.reply_resolver import (
    ReplyPayloadResolver,
    reply_message_ids,
)


class Reply:
    def __init__(self, id: str):
        self.id = id


class Bot:
    def __init__(self, payload, *, wrapped=True):
        self.payload = payload
        self.wrapped = wrapped
        self.calls = []

    async def call_action(self, *, action, message_id):
        self.calls.append((action, message_id))
        return {"data": self.payload} if self.wrapped else self.payload


class Event:
    def __init__(self, bot):
        self.bot = bot


def test_reply_message_ids_are_deduplicated() -> None:
    assert reply_message_ids([Reply("123"), Reply("123"), Reply("456")]) == (
        "123",
        "456",
    )


def test_resolver_fetches_and_caches_get_msg_payload() -> None:
    payload = {"raw": {"msgType": 10, "elements": []}}
    bot = Bot(payload)
    event = Event(bot)
    resolver = ReplyPayloadResolver()

    first = asyncio.run(resolver.resolve(event, [Reply("123")]))
    second = asyncio.run(resolver.resolve(event, [Reply("123")]))

    assert first == (payload,)
    assert second == (payload,)
    assert bot.calls == [("get_msg", 123)]


def test_resolver_accepts_already_unwrapped_get_msg_payload() -> None:
    payload = {"raw": {"msgType": 10, "elements": []}}
    resolver = ReplyPayloadResolver()

    result = asyncio.run(
        resolver.resolve(Event(Bot(payload, wrapped=False)), [Reply("456")])
    )

    assert result == (payload,)
