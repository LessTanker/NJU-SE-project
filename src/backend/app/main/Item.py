"""Item 业务对象；持久化映射由 OrmMapping 单独配置。"""

from uuid import uuid4

from ..exceptions.BusinessException import BusinessException
from ..validators.ItemValidator import ItemValidator


class Item:
    CATEGORIES = ("数码电子", "书籍教材", "生活好物", "运动户外", "服饰配件")
    id: str
    seller_id: str
    title: str
    category: str
    price: float | None
    image: str
    description: str
    condition: str
    location: str
    status: str
    reason: str
    created_at: int
    published_at: int | None
    version: int

    def __init__(self, **values):
        defaults = {
            "id": None,
            "seller_id": None,
            "title": "",
            "category": "",
            "price": None,
            "image": "",
            "description": "",
            "condition": "",
            "location": "",
            "status": "草稿",
            "reason": "",
            "created_at": None,
            "published_at": None,
            "version": 1,
        }
        defaults["id"] = uuid4().hex
        unknown = values.keys() - defaults.keys()
        if unknown:
            raise TypeError(f"Unknown fields: {sorted(unknown)}")
        for name, default in defaults.items():
            setattr(self, name, values.get(name, default))

    def _authorize(self, actor, action):
        BusinessException.authenticate(actor)
        BusinessException.require(actor.can(action, self), "没有此操作权限", 403)

    def _checkVersion(self, version):
        BusinessException.require(version == self.version, "商品已变化，请刷新后重试")

    def updateDetails(self, actor, data, version, submit=False):
        self._authorize(actor, "editItem")
        self._checkVersion(version)
        BusinessException.require(
            self.status in ("草稿", "审核驳回", "已下架", "在售"), "商品当前不可编辑"
        )
        BusinessException.require(
            submit or self.status in ("草稿", "审核驳回"), "修改后须重新提交审核"
        )
        fields = dict(data)
        fields["price"] = ItemValidator.validatePrice(fields.get("price"))
        fields["image"] = ItemValidator.validateImage(fields.get("image", ""))
        if submit:
            BusinessException.require(
                fields.get("title")
                and fields.get("category") in self.CATEGORIES
                and fields["image"]
                and fields["price"] is not None,
                "请填写标题、分类、图片和有效价格",
                422,
            )
        for key in (
            "title",
            "category",
            "price",
            "image",
            "description",
            "condition",
            "location",
        ):
            if key in fields:
                setattr(self, key, fields[key])
        if submit:
            self.status = "待审"
        self.reason = ""
        self.version += 1

    def withdrawReview(self, actor, version):
        self._authorize(actor, "withdrawItem")
        self._checkVersion(version)
        BusinessException.require(self.status == "待审", "审核已结束，无法撤回")
        self.status = "草稿"
        self.version += 1

    def takeOffShelf(self, actor, version):
        self._authorize(actor, "takeOffShelf")
        self._checkVersion(version)
        BusinessException.require(
            self.status == "在售", "只有在售且无有效预约的商品可以下架"
        )
        self.status = "已下架"
        self.version += 1

    def applyReview(self, admin, seller, approved, reason, version, now):
        self._authorize(admin, "reviewItem")
        self._checkVersion(version)
        BusinessException.require(self.status == "待审", "商品不在待审状态")
        BusinessException.require(approved is not None, "请选择审核结果", 422)
        BusinessException.require(approved or reason, "驳回须填写原因", 422)
        BusinessException.require(seller.id == self.seller_id, "卖家与商品不一致")
        BusinessException.require(seller.active or not approved, "卖家账号已停用")
        self.status = "在售" if approved else "审核驳回"
        self.reason = "" if approved else reason
        if approved:
            self.published_at = now
        self.version += 1

    def removeViolation(self, admin, reason, version):
        self._authorize(admin, "removeViolation")
        self._checkVersion(version)
        BusinessException.require(
            self.status not in ("违规下架", "已售出"), "终止状态不可修改"
        )
        BusinessException.require(reason, "请填写违规原因", 422)
        self.status, self.reason = "违规下架", reason
        self.version += 1

    def hold(self, buyer, seller, version):
        self._authorize(buyer, "createReservation")
        self._checkVersion(version)
        BusinessException.require(buyer.id != self.seller_id, "不能预约自己的商品")
        BusinessException.require(self.status == "在售", "商品已被预约或不再在售")
        BusinessException.require(
            seller.id == self.seller_id and seller.active, "卖家账号已停用"
        )
        BusinessException.require(
            buyer.hasContact() and seller.hasContact(), "预约前双方均须填写手机或微信号"
        )
        self.status = "预约中"
        self.version += 1

    def release(self):
        if self.status == "预约中":
            self.status = "在售"
            self.version += 1

    def markSold(self):
        BusinessException.require(self.status == "预约中", "商品状态与预约不一致")
        self.status = "已售出"
        self.version += 1

    def takeOffShelfForDisabledSeller(self, admin, seller):
        self._authorize(admin, "disableUser")
        BusinessException.require(
            seller.id == self.seller_id and not seller.active, "卖家未停用"
        )
        if self.status in ("在售", "预约中"):
            self.status = "已下架"
            self.version += 1

    def createSnapshot(self):
        return {
            "id": self.id,
            "sellerId": self.seller_id,
            "title": self.title,
            "category": self.category,
            "price": float(self.price) if self.price is not None else "",
            "image": self.image,
            "description": self.description,
            "condition": self.condition,
            "location": self.location,
            "status": self.status,
            "reason": self.reason,
            "createdAt": self.created_at,
            "publishedAt": self.published_at,
            "version": self.version,
        }
