"""无需网络端口和额外依赖的真实 ASGI 请求客户端。"""

import asyncio
import json
from http.cookies import SimpleCookie
from urllib.parse import quote, urlsplit


class AsgiClient:
    def __init__(self, application, token=None):
        self.application = application
        self.cookies = {"campus_session": token} if token else {}

    async def request(self, method, url, data=None, *, headers=None, raw=None):
        target = urlsplit(url)
        content = (
            raw
            if raw is not None
            else json.dumps(data or {}, ensure_ascii=False).encode()
        )
        fields = {
            "content-type": "application/json",
            "x-requested-with": "campus-web",
            **(headers or {}),
        }
        if self.cookies:
            fields["cookie"] = "; ".join(
                f"{key}={value}" for key, value in self.cookies.items()
            )
        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.4"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": target.path,
            "raw_path": target.path.encode(),
            "root_path": "",
            "query_string": quote(target.query, safe="=&%").encode(),
            "headers": [
                (key.encode(), value.encode()) for key, value in fields.items()
            ],
            "client": ("127.0.0.1", 10000),
            "server": ("127.0.0.1", 8000),
        }
        messages = []
        received = False
        completed = asyncio.Event()

        async def receive():
            nonlocal received
            if not received:
                received = True
                return {"type": "http.request", "body": content, "more_body": False}
            await completed.wait()
            return {"type": "http.disconnect"}

        async def send(message):
            messages.append(message)
            if message["type"] == "http.response.body" and not message.get(
                "more_body", False
            ):
                completed.set()

        await self.application(scope, receive, send)
        start = next(
            message for message in messages if message["type"] == "http.response.start"
        )
        for name, value in start["headers"]:
            if name == b"set-cookie":
                parsed = SimpleCookie(value.decode())
                for key, morsel in parsed.items():
                    if morsel.value:
                        self.cookies[key] = morsel.value
                    else:
                        self.cookies.pop(key, None)
        body = b"".join(
            message.get("body", b"")
            for message in messages
            if message["type"] == "http.response.body"
        )
        return start["status"], json.loads(body), dict(start["headers"])
