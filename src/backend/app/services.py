"""业务状态机。调用者负责开启事务，所有关联更新在一次提交中生效。"""

import base64
import binascii
import io
import re
from decimal import Decimal, InvalidOperation

from PIL import Image, UnidentifiedImageError
from sqlalchemy import select

from .models import Item, Log, Reservation, Trade, User
from .security import DUMMY_HASH, new_session, passwords, revoke_sessions

DAY = 86_400_000
CATEGORIES = ["数码电子", "书籍教材", "生活好物", "运动户外", "服饰配件"]
ACTIVE = ("待确认", "已确认")
ART = (
    "bag bike books camera coffee headphones helmet keyboard lamp monitor placeholder table".split()
)


class RuleError(Exception):
    def __init__(self, message, status=409):
        super().__init__(message)
        self.status = status


def require(condition, message, status=409):
    if not condition:
        raise RuleError(message, status)


def authenticated(user, role=None):
    require(user is not None, "请先登录后再操作", 401)
    require(role is None or user.role == role, "没有此操作权限", 403)
    return user


def get(db, model, record_id):
    row = db.get(model, record_id)
    require(row is not None, "记录不存在", 404)
    return row


def log(db, user, kind, target, detail, now, result="成功"):
    db.add(
        Log(
            actor_id=user.id if user else ("guest" if result == "失败" else "system"),
            type=kind,
            target_id=str(target)[:100],
            detail=detail,
            at=now,
            result=result,
        )
    )


def item_data(row):
    return {
        "id": row.id,
        "sellerId": row.seller_id,
        "title": row.title,
        "category": row.category,
        "price": float(row.price) if row.price is not None else "",
        "image": row.image,
        "description": row.description,
        "condition": row.condition,
        "location": row.location,
        "status": row.status,
        "reason": row.reason,
        "createdAt": row.created_at,
        "publishedAt": row.published_at,
        "version": row.version,
    }


def release(db, reservation):
    item = get(db, Item, reservation.item_id)
    if item.status == "预约中":
        item.status = "在售"
        item.version += 1


def expire(db, now):
    expired = db.scalars(
        select(Reservation).where(
            Reservation.status == "待确认", Reservation.created_at <= now - DAY
        )
    ).all()
    for row in expired:
        row.status, row.ended_at = "已超时", now
        row.reason = "卖家在 24 小时内未接受预约"
        release(db, row)
        log(db, None, "超时", row.id, row.reason, now)


def register(db, data, now):
    username = data.username.strip()
    require(re.fullmatch(r"[a-zA-Z0-9_\u4e00-\u9fff]{2,20}", username), "用户名格式不正确", 422)
    require(not db.scalar(select(User.id).where(User.username == username)), "用户名已被使用")
    user = User(
        username=username,
        password=passwords.hash(data.password),
        name=username,
        role="user",
        created_at=now,
    )
    db.add(user)
    db.flush()
    log(db, user, "注册", user.id, "创建普通账号", now)
    return new_session(db, user)


def login(db, data, now):
    user = db.scalar(select(User).where(User.username == data.username.strip()))
    valid = passwords.verify(data.password, user.password if user else DUMMY_HASH)
    require(user is not None and valid, "用户名或密码错误", 401)
    require(user.active, "账号已停用", 403)
    log(db, user, "登录", user.id, "建立登录会话", now)
    return new_session(db, user)


def profile(db, user, data, now):
    authenticated(user)
    for key, value in data.model_dump().items():
        setattr(user, key, value)
    log(db, user, "更新资料", user.id, "更新个人资料", now)


def image_value(value):
    if not value or value in [f"/images/{name}.svg" for name in ART]:
        return value
    match = re.fullmatch(r"data:image/(png|jpeg|webp);base64,(.+)", value, re.DOTALL)
    require(match, "图片须为 PNG、JPG 或 WebP", 422)
    try:
        raw = base64.b64decode(match[2], validate=True)
        require(len(raw) <= 2 * 1024 * 1024, "图片不得超过 2MB", 422)
        with Image.open(io.BytesIO(raw)) as image:
            require(image.format in {"PNG", "JPEG", "WEBP"}, "图片格式不正确", 422)
            require(image.width * image.height <= 20_000_000, "图片尺寸过大", 422)
            image.verify()
    except (
        ValueError,
        binascii.Error,
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
    ):
        raise RuleError("无法读取图片", 422) from None
    return value


def price_value(value):
    if value is None or value == "":
        return None
    text = str(value)
    try:
        amount = Decimal(text)
        require(
            re.fullmatch(r"(?:0|[1-9]\d{0,4})(?:\.\d{1,2})?", text)
            and amount.is_finite()
            and Decimal("0.01") <= amount <= Decimal("99999.99"),
            "价格须为 0.01—99999.99 元，最多两位小数",
            422,
        )
        return amount
    except InvalidOperation:
        raise RuleError("价格格式不正确", 422) from None


def check_version(item, version):
    require(version == item.version, "商品已变化，请刷新后重试")


def save_item(db, user, data, now, item_id=None):
    authenticated(user, "user")
    if item_id:
        item = get(db, Item, item_id)
        require(item.seller_id == user.id, "只能编辑自己的商品", 403)
        check_version(item, data.version)
        require(item.status in ("草稿", "审核驳回", "已下架", "在售"), "商品当前不可编辑")
        require(data.submit or item.status in ("草稿", "审核驳回"), "修改后须重新提交审核")
    else:
        item = Item(seller_id=user.id, status="草稿", created_at=now, version=0)
        db.add(item)
    before = {"status": item.status, "price": str(item.price)}
    fields = data.fields.model_dump()
    fields["price"] = price_value(fields["price"])
    fields["image"] = image_value(fields["image"])
    if data.submit:
        require(
            fields["title"]
            and fields["category"] in CATEGORIES
            and fields["image"]
            and fields["price"] is not None,
            "请填写标题、分类、图片和有效价格",
            422,
        )
    # 违规下架的内容不能直接原样再发布。
    if data.submit:
        duplicate = db.scalar(
            select(Item.id).where(
                Item.seller_id == user.id,
                Item.status == "违规下架",
                Item.title == fields["title"],
                Item.description == fields["description"],
                Item.image == fields["image"],
            )
        )
        require(not duplicate, "违规商品不得原样重发")
    for key, value in fields.items():
        setattr(item, key, value)
    item.status = "待审" if data.submit else item.status
    item.reason = ""
    item.version += 1
    db.flush()
    log(
        db,
        user,
        "提交审核" if data.submit else "保存草稿",
        item.id,
        f"{before} → 状态={item.status}, 价格={item.price}",
        now,
    )
    if before["price"] not in ("None", str(item.price)):
        log(db, user, "改价", item.id, f"{before['price']} → {item.price}", now)
    return item_data(item)


def item_action(db, user, item_id, action, data, now):
    authenticated(user)
    item = get(db, Item, item_id)
    if action in ("review", "violation"):
        authenticated(user, "admin")
    else:
        require(item.seller_id == user.id, "只能操作自己的商品", 403)
    check_version(item, data.version)
    before = item.status
    if action == "withdraw":
        require(before == "待审", "审核已结束，无法撤回")
        item.status, kind = "草稿", "撤回审核"
    elif action == "offshelf":
        require(before == "在售", "只有在售且无有效预约的商品可以下架")
        item.status, kind = "已下架", "下架"
    elif action == "review":
        require(before == "待审", "商品不在待审状态")
        require(data.approved is not None, "请选择审核结果", 422)
        require(data.approved or data.reason, "驳回须填写原因", 422)
        require(get(db, User, item.seller_id).active or not data.approved, "卖家账号已停用")
        item.status = "在售" if data.approved else "审核驳回"
        item.reason = "" if data.approved else data.reason
        if data.approved:
            item.published_at = now
        kind = "审核通过" if data.approved else "审核驳回"
    elif action == "violation":
        require(before not in ("违规下架", "已售出"), "终止状态不可修改")
        require(data.reason, "请填写违规原因", 422)
        item.status, item.reason, kind = "违规下架", data.reason, "违规下架"
        for row in db.scalars(
            select(Reservation).where(
                Reservation.item_id == item.id, Reservation.status.in_(ACTIVE)
            )
        ):
            row.status, row.ended_at = "已取消", now
            row.reason = "商品违规下架：" + data.reason
    else:
        raise RuleError("不支持此操作", 404)
    item.version += 1
    log(db, user, kind, item.id, f"{before} → {item.status}；{data.reason}", now)
    return item_data(item)


def reserve(db, user, item_id, data, now):
    authenticated(user, "user")
    previous = db.scalar(
        select(Reservation).where(
            Reservation.buyer_id == user.id, Reservation.request_id == data.requestId
        )
    )
    if previous:
        require(previous.item_id == item_id, "请求编号已用于另一商品")
        return previous
    item = get(db, Item, item_id)
    check_version(item, data.version)
    require(item.seller_id != user.id, "不能预约自己的商品")
    require(item.status == "在售", "商品已被预约或不再在售")
    seller = get(db, User, item.seller_id)
    require(seller.active, "卖家账号已停用")
    require(
        (user.phone or user.wechat) and (seller.phone or seller.wechat),
        "预约前双方均须填写手机或微信号",
    )
    row = Reservation(
        item_id=item.id,
        seller_id=item.seller_id,
        buyer_id=user.id,
        request_id=data.requestId,
        price=item.price,
        snapshot=item_data(item),
        status="待确认",
        created_at=now,
    )
    db.add(row)
    item.status = "预约中"
    item.version += 1
    db.flush()
    log(db, user, "预约", row.id, f"商品={item.id}；在售 → 预约中；价格={row.price}", now)
    return row


def reservation_action(db, user, reservation_id, action, data, now):
    authenticated(user, "user")
    row = get(db, Reservation, reservation_id)
    require(user.id in (row.buyer_id, row.seller_id), "只能操作本人参与的预约", 403)
    if action == "confirm" and row.status == "已完成":
        return row
    require(row.status in ACTIVE, "预约已经结束，请查看最新记录")
    before = row.status
    if action in ("accept", "reject"):
        require(user.id == row.seller_id, "只有卖家可以处理预约", 403)
        require(row.status == "待确认", "只能处理待确认预约")
        require(now < row.created_at + DAY, "预约已超时")
        if action == "accept":
            row.status, row.accepted_at, kind = "已确认", now, "接受预约"
        else:
            row.status, row.ended_at, kind = "已拒绝", now, "拒绝"
            row.reason = data.reason or "卖家拒绝了预约"
            release(db, row)
    elif action == "cancel":
        row.status, row.ended_at, kind = "已取消", now, "取消"
        row.reason = data.reason or "参与者取消预约"
        release(db, row)
    elif action == "confirm":
        require(row.status == "已确认", "卖家接受预约后才能确认交接")
        field = "buyer_confirmed_at" if user.id == row.buyer_id else "seller_confirmed_at"
        if getattr(row, field):
            return row
        setattr(row, field, now)
        kind = "确认交接"
        if row.buyer_confirmed_at and row.seller_confirmed_at:
            row.status, row.completed_at, kind = "已完成", now, "成交"
            item = get(db, Item, row.item_id)
            require(item.status == "预约中", "商品状态与预约不一致")
            item.status = "已售出"
            item.version += 1
            db.add(
                Trade(
                    reservation_id=row.id,
                    item_id=row.item_id,
                    buyer_id=row.buyer_id,
                    seller_id=row.seller_id,
                    price=row.price,
                    snapshot=row.snapshot,
                    buyer_confirmed_at=row.buyer_confirmed_at,
                    seller_confirmed_at=row.seller_confirmed_at,
                    completed_at=now,
                )
            )
    else:
        raise RuleError("不支持此操作", 404)
    log(db, user, kind, row.id, f"{before} → {row.status}；{row.reason}", now)
    return row


def disable_user(db, user, user_id, data, now):
    authenticated(user, "admin")
    target = get(db, User, user_id)
    require(target.role != "admin" and target.active, "该账号不可停用")
    require(data.reason, "请填写停用原因", 422)
    target.active, target.reason = False, data.reason
    revoke_sessions(db, target.id)
    # 先下架卖家商品，再释放其买家预约，避免把停用卖家的商品重新上架。
    for item in db.scalars(
        select(Item).where(Item.seller_id == target.id, Item.status.in_(("在售", "预约中")))
    ):
        item.status = "已下架"
        item.version += 1
    for row in db.scalars(
        select(Reservation).where(
            (Reservation.buyer_id == target.id) | (Reservation.seller_id == target.id),
            Reservation.status.in_(ACTIVE),
        )
    ):
        row.status, row.ended_at = "已取消", now
        row.reason = "账号停用：" + data.reason
        release(db, row)
        log(db, None, "系统取消", row.id, row.reason, now)
    log(db, user, "账号停用", target.id, data.reason, now)
