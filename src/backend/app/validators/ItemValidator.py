"""商品价格和图片的纯输入校验。"""

import base64
import binascii
import io
import re
from decimal import Decimal, InvalidOperation

from PIL import Image, UnidentifiedImageError

from ..exceptions.BusinessException import BusinessException


class ItemValidator:
    ART = "bag bike books camera coffee headphones helmet keyboard lamp monitor placeholder table".split()

    @staticmethod
    def validateImage(value):
        if not value or value in [f"/images/{name}.svg" for name in ItemValidator.ART]:
            return value
        match = re.fullmatch("data:image/(png|jpeg|webp);base64,(.+)", value, re.DOTALL)
        BusinessException.require(match, "图片须为 PNG、JPG 或 WebP", 422)
        try:
            raw = base64.b64decode(match[2], validate=True)
            BusinessException.require(
                len(raw) <= 2 * 1024 * 1024, "图片不得超过 2MB", 422
            )
            with Image.open(io.BytesIO(raw)) as image:
                BusinessException.require(
                    image.format in {"PNG", "JPEG", "WEBP"}, "图片格式不正确", 422
                )
                BusinessException.require(
                    image.width * image.height <= 20000000, "图片尺寸过大", 422
                )
                image.verify()
        except (
            ValueError,
            binascii.Error,
            UnidentifiedImageError,
            OSError,
            SyntaxError,
            Image.DecompressionBombError,
        ):
            raise BusinessException("无法读取图片", 422) from None
        return value

    @staticmethod
    def validatePrice(value):
        if value is None or value == "":
            return None
        text = str(value)
        try:
            amount = Decimal(text)
            BusinessException.require(
                re.fullmatch("(?:0|[1-9]\\d{0,4})(?:\\.\\d{1,2})?", text)
                and amount.is_finite()
                and (Decimal("0.01") <= amount <= Decimal("99999.99")),
                "价格须为 0.01—99999.99 元，最多两位小数",
                422,
            )
            return amount
        except InvalidOperation:
            raise BusinessException("价格格式不正确", 422) from None
