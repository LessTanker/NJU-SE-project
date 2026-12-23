"""Validation for common-v1. Parse the body only after checking permissions."""

import json
import re
from decimal import Decimal, InvalidOperation

from ...exceptions.BusinessException import BusinessException

IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def check(valid, message="请求参数不符合约定"):
    if not valid:
        raise BusinessException(message, 422, "INVALID_REQUEST")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate key")
    return obj


def reject_constant(_):
    raise ValueError("not JSON")


def fields(request, raw, required, optional=()):
    media = request.headers.getlist("content-type")
    if len(media) != 1 or not re.fullmatch(
        r'application/json(?:\s*;\s*charset\s*=\s*(?:"utf-8"|utf-8))?',
        media[0].strip(),
        re.IGNORECASE,
    ):
        raise BusinessException("请使用 UTF-8 JSON", 415, "UNSUPPORTED_MEDIA_TYPE")
    try:
        body = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
            parse_float=Decimal,
            parse_int=Decimal,
        )
    except (ValueError, RecursionError):
        raise BusinessException(
            "JSON 损坏或存在重复字段", 400, "INVALID_JSON"
        ) from None
    except InvalidOperation:
        raise BusinessException("数值超出范围", 422, "INVALID_REQUEST") from None
    check(
        isinstance(body, dict) and required <= body.keys() <= required.union(optional)
    )
    return body


def credentials(request, raw, register=False):
    data = fields(
        request, raw, {"username", "password"}, {"displayName"} if register else ()
    )
    name, password = data["username"], data["password"]
    check(
        isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9_.-]{2,31}", name),
        "用户名格式不正确",
    )
    check(
        isinstance(password, str)
        and 8 <= len(password) <= 128
        and not re.search(r"[\ud800-\udfff]", password),
        "密码格式不正确",
    )
    display = data.get("displayName", name)
    check(
        isinstance(display, str)
        and 1 <= len(display) <= 80
        and display.strip(" ")
        and not re.search(r"[\x00-\x1f\x7f\ud800-\udfff]", display),
        "显示名格式不正确",
    )
    return name, password, display


def access(request, raw):
    body = fields(request, raw, {"role", "status"})
    check(
        body["role"] in ("admin", "buyer") and body["status"] in ("active", "disabled")
    )
    return body["role"], body["status"]


def item_id(request):
    query = request.query_params.multi_items()
    if not query and request.method in ("GET", "POST"):
        return None
    check(
        request.method != "POST"
        and len(query) == 1
        and query[0][0] == "id"
        and IDENTIFIER.fullmatch(query[0][1]),
        "请提供唯一有效的商品 ID",
    )
    return query[0][1]


def cents(request, raw):
    value = fields(request, raw, {"value"})["value"]
    check(
        isinstance(value, Decimal)
        and 0 <= value <= 1_000_000
        and value == value.to_integral_value(),
        "标价应为 0 至 1000000 的整数分",
    )
    return int(value)
