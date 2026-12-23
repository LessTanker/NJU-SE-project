"""Create, price and retrieve market listings."""

from decimal import Decimal
from time import time_ns

from ..exceptions.BusinessException import BusinessException
from ..main.Item import Item
from ..repositories import items as repo
from ..validators.ItemValidator import ItemValidator


def price_in_yuan(cents):
    # The public API accepts free listings. Keep the website's positive minimum.
    return (
        ItemValidator.validatePrice(Decimal(cents).scaleb(-2))
        if cents
        else Decimal("0.00")
    )


def create_item(db, seller, cents):
    item = Item(
        seller_id=seller,
        category="生活好物",
        price=price_in_yuan(cents),
        image=ItemValidator.validateImage("/images/placeholder.svg"),
        created_at=time_ns() // 1_000_000,
        status="在售",
    )
    item.title = f"校园闲置-{item.id[:8]}"

    repo.insert(db, item)
    return {"id": item.id}


def read_items(db, key):
    if key is None:
        return {"items": repo.list_items(db)}
    row = repo.find(db, key)
    BusinessException.require(row is not None, "商品不存在或已删除", 404)
    return dict(row)


def update_price(db, key, cents):
    value = int(price_in_yuan(cents) * 100)
    BusinessException.require(
        repo.update_price(db, key, value), "商品不存在或已删除", 404
    )
    return {"id": key, "value": value}


def delete_item(db, key):
    BusinessException.require(repo.delete(db, key), "商品不存在或已删除", 404)
