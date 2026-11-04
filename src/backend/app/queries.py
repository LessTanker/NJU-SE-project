"""按访问者过滤输出；密码、会话凭据和无权读取的联系方式不出库。"""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select

from .models import Item, Log, Reservation, Trade, User
from .services import CATEGORIES, authenticated, get, item_data, log, require


def user_data(row, *, contact=False, account=False):
    result = {
        "id": row.id,
        "name": row.name,
        "department": row.department,
        "role": row.role,
        "active": row.active,
    }
    if account:
        result.update(username=row.username, reason=row.reason, createdAt=row.created_at)
    if contact:
        result.update(phone=row.phone, wechat=row.wechat)
    return result


def reservation_data(row):
    return {
        "id": row.id,
        "itemId": row.item_id,
        "buyerId": row.buyer_id,
        "sellerId": row.seller_id,
        "requestId": row.request_id,
        "price": float(row.price),
        "snapshot": row.snapshot,
        "status": row.status,
        "reason": row.reason,
        "createdAt": row.created_at,
        "acceptedAt": row.accepted_at,
        "buyerConfirmedAt": row.buyer_confirmed_at,
        "sellerConfirmedAt": row.seller_confirmed_at,
        "endedAt": row.ended_at,
        "completedAt": row.completed_at,
    }


def trade_data(row):
    return {
        "id": row.id,
        "reservationId": row.reservation_id,
        "itemId": row.item_id,
        "buyerId": row.buyer_id,
        "sellerId": row.seller_id,
        "price": float(row.price),
        "snapshot": row.snapshot,
        "buyerConfirmedAt": row.buyer_confirmed_at,
        "sellerConfirmedAt": row.seller_confirmed_at,
        "completedAt": row.completed_at,
    }


def log_data(row):
    return {
        "id": row.id,
        "actorId": row.actor_id,
        "at": row.at,
        "type": row.type,
        "targetId": row.target_id,
        "detail": row.detail,
        "result": row.result,
    }


def state(db, user, demo=False):
    result = {
        "user": None,
        "users": [],
        "items": [],
        "reservations": [],
        "trades": [],
        "logs": [],
        "demo": demo,
    }
    if not user:
        return result
    result["user"] = user_data(user, contact=True, account=True)
    reservations = db.scalars(
        select(Reservation)
        .where(or_(Reservation.buyer_id == user.id, Reservation.seller_id == user.id))
        .order_by(Reservation.created_at.desc())
    ).all()
    trades = db.scalars(
        select(Trade)
        .where(or_(Trade.buyer_id == user.id, Trade.seller_id == user.id))
        .order_by(Trade.completed_at.desc())
    ).all()
    result["reservations"] = [reservation_data(row) for row in reservations]
    result["trades"] = [trade_data(row) for row in trades]
    accessible = select(Item).where(Item.seller_id == user.id)
    if user.role == "admin":
        accessible = select(Item).where(Item.status == "待审")
    rows = {row.id: item_data(row) for row in db.scalars(accessible)}
    # 非卖家从自己的预约快照读取历史，避免后续修改覆盖旧记录。
    for reservation in reservations:
        if reservation.item_id not in rows:
            item = db.get(Item, reservation.item_id)
            rows[item.id] = {**reservation.snapshot, "status": item.status, "version": item.version}
    result["items"] = list(rows.values())
    visible_ids = {user.id} | {item["sellerId"] for item in rows.values()}
    contacts = {user.id}
    for row in reservations:
        visible_ids.update((row.buyer_id, row.seller_id))
        if row.status in ("已确认", "已完成"):
            contacts.update((row.buyer_id, row.seller_id))
    users = select(User) if user.role == "admin" else select(User).where(User.id.in_(visible_ids))
    result["users"] = [
        user_data(
            row, contact=row.id in contacts, account=row.id == user.id or user.role == "admin"
        )
        for row in db.scalars(users)
    ]
    return result


def item_detail(db, user, item_id):
    item = get(db, Item, item_id)
    data = item_data(item)
    if item.status != "在售" and not (user and (user.role == "admin" or item.seller_id == user.id)):
        authenticated(user)
        history = db.scalar(
            select(Reservation)
            .where(Reservation.item_id == item_id, Reservation.buyer_id == user.id)
            .order_by(Reservation.created_at.desc())
        )
        require(history, "无权查看该商品", 403)
        data = {**history.snapshot, "status": item.status, "version": item.version}
    return {"item": data, "seller": user_data(get(db, User, item.seller_id))}


def paginated(db, statement, serializer, page=1, size=24):
    total = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery()))
    rows = db.scalars(statement.offset((page - 1) * size).limit(size)).all()
    return {"rows": [serializer(row) for row in rows], "total": total, "page": page, "size": size}


def items(
    db,
    user,
    *,
    admin=False,
    q="",
    category="",
    status="",
    minimum=None,
    maximum=None,
    sort="new",
    page=1,
    size=24,
):
    statement = select(Item)
    if admin:
        authenticated(user, "admin")
        if status:
            statement = statement.where(Item.status == status)
    else:
        statement = statement.where(Item.status == "在售")
    if q:
        # 不把用户输入中的 %、_ 当作 SQL 通配符。
        statement = statement.where(
            or_(
                Item.title.icontains(q, autoescape=True),
                Item.description.icontains(q, autoescape=True),
            )
        )
    if category:
        statement = statement.where(Item.category == category)
    if minimum is not None:
        statement = statement.where(Item.price >= minimum)
    if maximum is not None:
        statement = statement.where(Item.price <= maximum)
    require(minimum is None or maximum is None or minimum <= maximum, "价格区间不正确", 422)
    order = {"new": Item.published_at.desc(), "low": Item.price.asc(), "high": Item.price.desc()}
    statement = statement.order_by(order.get(sort, order["new"]), Item.id)
    return paginated(db, statement, item_data, page, size)


def bounds(start, end):
    try:
        first, last = date.fromisoformat(start), date.fromisoformat(end)
        require(first <= last, "开始日期不能晚于结束日期", 422)
        zone = ZoneInfo("Asia/Shanghai")
        return (
            int(datetime.combine(first, time.min, zone).timestamp() * 1000),
            int(datetime.combine(last + timedelta(days=1), time.min, zone).timestamp() * 1000),
        )
    except ValueError:
        from .services import RuleError

        raise RuleError("日期格式不正确", 422) from None


def logs(db, user, *, actor="", kind="", start="", end="", page=1, size=50):
    authenticated(user, "admin")
    statement = select(Log)
    if actor:
        statement = statement.where(Log.actor_id == actor)
    if kind:
        statement = statement.where(Log.type == kind)
    if start or end:
        lower, upper = bounds(start or "1970-01-01", end or "9998-12-31")
        statement = statement.where(Log.at >= lower, Log.at < upper)
    result = paginated(db, statement.order_by(Log.at.desc(), Log.id), log_data, page, size)
    result["types"] = list(db.scalars(select(Log.type).distinct().order_by(Log.type)))
    return result


def statistics(db, user, start, end):
    authenticated(user, "admin")
    lower, upper = bounds(start, end)
    counts = dict(
        db.execute(
            select(Item.category, func.count()).where(Item.status == "在售").group_by(Item.category)
        ).all()
    )
    return {
        "counts": [
            {"category": category, "count": counts.get(category, 0)} for category in CATEGORIES
        ],
        "tradeCount": db.scalar(
            select(func.count())
            .select_from(Trade)
            .where(Trade.completed_at >= lower, Trade.completed_at < upper)
        ),
        "activeUsers": db.scalar(
            select(func.count()).select_from(User).where(User.role == "user", User.active.is_(True))
        ),
    }


def inspect(db, user, user_id, data, now):
    authenticated(user, "admin")
    require(data.reason, "必须填写核查依据", 422)
    target = get(db, User, user_id)
    log(db, user, "管理员核查", user_id, data.reason, now)
    trades = db.scalars(
        select(Trade).where(or_(Trade.buyer_id == user_id, Trade.seller_id == user_id))
    )
    return {
        "user": user_data(target, contact=True, account=True),
        "trades": [trade_data(row) for row in trades],
    }
