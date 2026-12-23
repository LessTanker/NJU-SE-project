"""Local HTTP regression test. Only the private temporary database is modified."""

# The backend workflow discovers unittest modules with Test*.py.
# ruff: noqa: N999

import json
import os
import secrets
import sqlite3
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from socket import SO_REUSEADDR, SOL_SOCKET, socket
from tempfile import TemporaryDirectory

BACKEND = Path(__file__).resolve().parents[2]
CODE = Path(os.environ.get("MARKET_APP_DIR", BACKEND)).resolve()
BOOT = secrets.token_urlsafe(32)
ADMIN = {"username": "market_admin", "password": secrets.token_urlsafe(20)}
BUYER = {"username": "market_user", "password": secrets.token_urlsafe(20)}
LOGIN = "auth/login"


@contextmanager
def server(directory, token=BOOT):
    # Refuse to contact another local service if the test port is already in use.
    with socket() as probe:
        if os.name != "nt":
            probe.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
        probe.bind(("127.0.0.1", 8080))
    env = dict(
        os.environ,
        MARKET_DATA_DIR=str(directory),
        COURSE_BOOTSTRAP_TOKEN=token,
        PYTHONDONTWRITEBYTECODE="1",
    )
    with subprocess.Popen(
        [sys.executable, "-m", "app.api.v1"],
        cwd=CODE,
        env=env,
        stdout=subprocess.DEVNULL,
    ) as process:
        try:
            for _ in range(80):
                time.sleep(0.1)
                if process.poll() is not None:
                    raise RuntimeError("Could not start server")
                if (directory / "market.sqlite3").exists():
                    try:
                        call("GET", "ready", 200)
                        break
                    except ConnectionError:
                        pass
            else:
                raise TimeoutError
            yield
        finally:
            process.terminate()
            process.wait(timeout=10)


def call(
    method,
    path,
    expected,
    token=None,
    body=None,
    code=None,
    media="application/json",
    show=None,
):
    headers = {}
    if token:
        headers["Authorization"] = "Bearer " + token
    if body is not None:
        headers["Content-Type"] = media
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
    conn = HTTPConnection("127.0.0.1", 8080, timeout=10)
    try:
        conn.request(method, "/v1/" + path, body=body, headers=headers)
        res = conn.getresponse()
        raw = res.read()
    finally:
        conn.close()
    data = json.loads(raw) if raw else None
    assert res.status == expected, (method, path, expected, res.status)
    if expected >= 400:
        assert set(data) == {"code", "message"} and data["message"]
        if code:
            assert data["code"] == code
    if expected == 401:
        assert res.getheader("WWW-Authenticate")
        if path != LOGIN:
            assert res.getheader("WWW-Authenticate") == "Bearer"
    if expected == 204:
        assert raw == b""

    if show:
        safe = data.get("user", data) if data else None
        if expected >= 400:
            safe = data["code"]
        if path == "item" and method == "GET":
            safe = [(r["id"][:8], r["value"]) for r in data["items"]]
        if path.startswith("item") and isinstance(safe, dict) and "id" in safe:
            safe = {**safe, "id": safe["id"][:8]}
        target = path[:16] if path.startswith("item?id=") else path
        print(
            f"{show:<10} {method:<6} /v1/{target:<20} {expected}   {res.status}   "
            + (
                "empty"
                if safe is None
                else json.dumps(safe, ensure_ascii=False, separators=(",", ":"))
            )
        )
    return data


def race(path, token, fields):
    def run():
        try:
            call("POST", path, 201, token, fields)
            return 201
        except AssertionError as exc:
            if exc.args[0] == ("POST", path, 201, 409):
                return 409
            raise

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: run(), range(2)))
    assert sorted(results) == [201, 409]


def check_market(directory):
    with server(directory, ""):
        call("POST", "bootstrap", 401, BOOT, ADMIN, "UNAUTHENTICATED")
    with server(directory):
        call("POST", "accounts", 409, body=BUYER, code="NOT_INITIALIZED")
        call("POST", "bootstrap", 401, body=b"{", code="UNAUTHENTICATED")
        call("POST", "bootstrap", 401, "wrong", ADMIN)
        call("POST", "bootstrap", 422, BOOT, {**ADMIN, "role": "admin"})
        print("## 01")
        assert not call("GET", "ready", 200, show="guest")["initialized"]
        a = call("POST", "bootstrap", 201, BOOT, ADMIN, show="bootstrap")
        assert call("GET", "ready", 200, show="guest")["initialized"]
        login = call("POST", LOGIN, 200, body=ADMIN, show="admin")
        admin = login["accessToken"]
        assert a == login["user"] == call("GET", "me", 200, admin, show="admin")
        assert a == {
            "id": a["id"],
            "username": "market_admin",
            "displayName": "课程业务管理员",
            "role": "admin",
            "status": "active",
        }
        call("GET", "me", 401, BOOT)
        call("POST", "bootstrap", 409, BOOT, ADMIN, "ALREADY_INITIALIZED")
        print("## 02")
        b = call("POST", "accounts", 201, body=BUYER, show="guest")
        assert b["role"] == "buyer" and b["displayName"] == BUYER["username"]
        call("POST", "accounts", 409, body=BUYER, code="USERNAME_TAKEN", show="guest")
        buyer = call("POST", LOGIN, 200, body=BUYER, show="buyer")["accessToken"]
        call("GET", "accounts", 403, buyer, code="FORBIDDEN", show="buyer")
        another = call("POST", LOGIN, 200, body=BUYER)["accessToken"]
        assert buyer != another
        call("POST", "auth/logout", 204, another, show="buyer #2")
        call("GET", "me", 401, another, code="UNAUTHENTICATED", show="buyer #2")
        assert call("GET", "me", 200, buyer, show="buyer #1") == b
        print("## 03")
        first, second = [
            call("POST", "item", 201, admin, {"value": 990}, show="admin 990")["id"]
            for _ in range(2)
        ]
        assert first != second
        p, q = ["item?id=" + key for key in (first, second)]
        call("GET", "item", 200, buyer, show="buyer")
        call("PATCH", p, 403, buyer, {"value": 1200}, "FORBIDDEN", show="buyer 1200")
        assert call("GET", p, 200, buyer, show="buyer")["value"] == 990
        assert call("PATCH", p, 200, admin, {"value": 1200}, show="admin 1200") == {
            "id": first,
            "value": 1200,
        }
        assert call("GET", q, 200, buyer, show="buyer")["value"] == 990
        call("DELETE", q, 204, admin, show="admin")
        call("GET", q, 404, buyer, code="NOT_FOUND", show="buyer")
        expected = {"items": [{"id": first, "value": 1200}]}
        assert call("GET", "item", 200, buyer, show="buyer") == expected
        print("## 04")
        call("PATCH", q, 404, admin, {"value": 1})
        call("DELETE", q, 404, admin)
        for method, path in [
            ("POST", "item"),
            ("PATCH", "item?bad"),
            ("DELETE", q),
            ("PUT", "accounts/1/access"),
        ]:
            call(method, path, 401, body=b"{", media="text/plain")
            call(method, path, 403, buyer, b"{", media="text/plain")
        for query in ("?id=", "?id=x&id=x", "?foo=1", "?id=$", "?id=x&foo=y"):
            call("GET", "item" + query, 422, buyer)
        call("POST", p, 422, admin, {"value": 1})
        call("DELETE", "item", 422, admin)
        call("PATCH", "item", 422, admin, {"value": 0})
        for raw in (
            b"{",
            b'{"value":0,"value":1}',
            b'{"value":NaN}',
            b'{"value":"\xff"}',
        ):
            call("PATCH", p, 400, admin, raw, "INVALID_JSON")
        call("PATCH", p, 415, admin, {}, "UNSUPPORTED_MEDIA_TYPE", "text/plain")
        for raw in (
            {},
            [],
            {"x": 0},
            b'{"value":1.0000000000000000001}',
            *[{"value": v} for v in (-1, 9.9, True, False, "990", None, 1000001)],
        ):
            call("PATCH", p, 422, admin, raw, "INVALID_REQUEST")
        assert call("GET", "item", 200, buyer) == expected
        for v in (0, 1, 990.0, 1000000):
            key = call("POST", "item", 201, admin, {"value": v})["id"]
            assert key != second
            target = "item?id=" + key
            assert call("GET", target, 200, buyer) == {"id": key, "value": int(v)}
            call("DELETE", target, 204, admin)
        for fields in (
            {"role": "admin"},
            {"status": "active"},
            {"displayName": " "},
            {"displayName": None},
            {"username": "abc\n"},
            {"password": "👋" * 7},
            {"displayName": "a\tb"},
            {"password": "\ud800" * 8},
        ):
            call("POST", "accounts", 422, body={**BUYER, **fields})
        race("accounts", None, {"username": "race_user", "password": "👋" * 8})
        access = "accounts/" + b["id"] + "/access"
        old = {"role": "buyer", "status": "active"}
        call("PUT", "accounts/1/access", 403, admin, old)
        call("PUT", "accounts/missing/access", 404, admin, old)
        call("PUT", access, 422, admin, {**old, "role": "unknown"})
        assert call("PUT", access, 200, admin, old) == b
        assert call("GET", "me", 200, buyer) == b
        another = call("POST", LOGIN, 200, body=BUYER)["accessToken"]
        call("PUT", access, 200, admin, {**old, "role": "admin"})
        for t in [buyer, another]:
            call("GET", "me", 401, t)
        elevated = call("POST", LOGIN, 200, body=BUYER)["accessToken"]
        call("PUT", "accounts/1/access", 403, elevated, old)
        call("PUT", access, 403, elevated, old)
        call("PUT", access, 200, admin, {**old, "status": "disabled"})
        call("GET", "me", 401, elevated)
        call("POST", LOGIN, 401, body=BUYER, code="INVALID_CREDENTIALS")
        call("POST", "accounts", 409, body=BUYER, code="USERNAME_TAKEN")
        assert any(
            row["status"] == "disabled"
            for row in call("GET", "accounts", 200, admin)["items"]
        )
        call("PUT", access, 200, admin, old)
        call("GET", "me", 401, elevated)
    with server(directory):
        assert call("GET", "ready", 200, show="guest")["initialized"]
        call(
            "POST",
            "bootstrap",
            409,
            BOOT,
            ADMIN,
            "ALREADY_INITIALIZED",
            show="bootstrap",
        )
        for body, account in [(ADMIN, a), (BUYER, b)]:
            login = call("POST", LOGIN, 200, body=body, show=account["role"])
            assert login["user"] == account
        assert call("GET", "item", 200, login["accessToken"], show="buyer") == expected
    with sqlite3.connect(directory / "market.sqlite3") as db:
        assert db.execute("SELECT cents FROM items").fetchall() == [(1200,)]
    db.close()


class TestPublicApi(unittest.TestCase):
    def test_public_api(self):
        with TemporaryDirectory(prefix=".test-", dir=BACKEND) as directory:
            check_market(Path(directory))

    def test_concurrent_bootstrap(self):
        with (
            TemporaryDirectory(prefix=".test-", dir=BACKEND) as directory,
            server(Path(directory)),
        ):
            race("bootstrap", BOOT, ADMIN)


if __name__ == "__main__":
    unittest.main()
