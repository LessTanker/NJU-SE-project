"""每个请求独立创建的 HTTP 输入适配器。"""

import copy
import math

from .exceptions.BusinessException import BusinessException
from .infrastructure.SessionManager import SessionManager


class Request:
    def __init__(self, native):
        self.native = native

    def getPath(self):
        return dict(self.native.path_params)

    def getQuery(self):
        return dict(self.native.query_params)

    async def getBody(self):
        try:
            body = await self.native.json()
        except (ValueError, UnicodeError):
            raise BusinessException("请求正文必须是 JSON 对象", 422) from None
        BusinessException.require(
            isinstance(body, dict), "请求正文必须是 JSON 对象", 422
        )
        return body

    def getSessionToken(self):
        return self.native.cookies.get(SessionManager.COOKIE)

    @classmethod
    def validate(cls, data, rules):
        BusinessException.require(isinstance(data, dict), "输入必须为对象", 422)
        BusinessException.require(
            not (data.keys() - rules.keys()), "请求包含不允许的字段", 422
        )
        result = {}
        for name, rule in rules.items():
            if name not in data:
                BusinessException.require(
                    not rule.get("required"), f"缺少字段：{name}", 422
                )
                if "default" not in rule:
                    continue
                value = copy.deepcopy(rule["default"])
            else:
                value = data[name]
            if value is None and rule.get("nullable"):
                result[name] = None
                continue
            expected = rule["type"]
            if rule.get("coerce") and isinstance(value, str):
                try:
                    if expected is bool:
                        if value not in ("true", "false"):
                            raise ValueError()
                        value = value == "true"
                    elif expected in (int, float):
                        value = expected(value)
                except ValueError:
                    raise BusinessException(f"字段格式错误：{name}", 422) from None
            valid = isinstance(value, expected)
            if isinstance(value, bool) and expected is not bool:
                valid = False
            BusinessException.require(valid, f"字段类型错误：{name}", 422)
            if isinstance(value, str) and rule.get("strip", True):
                value = value.strip()
            if isinstance(value, float):
                BusinessException.require(
                    math.isfinite(value), f"字段必须为有限数值：{name}", 422
                )
            measure = len(value) if isinstance(value, str) else value
            for bound, compare in (("min", "minimum"), ("max", "maximum")):
                if bound in rule:
                    okay = (
                        measure >= rule[bound]
                        if compare == "minimum"
                        else measure <= rule[bound]
                    )
                    BusinessException.require(okay, f"字段超出范围：{name}", 422)
            if "choices" in rule:
                BusinessException.require(
                    value in rule["choices"], f"字段取值错误：{name}", 422
                )
            if "schema" in rule:
                value = cls.validate(value, rule["schema"])
            result[name] = value
        return result
