"""八个 HTTP 入口及其事务协调；业务状态规则由领域对象实现。"""

import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import Request as HttpRequest
from sqlalchemy import or_, select
from starlette.concurrency import run_in_threadpool

from .exceptions.BusinessException import BusinessException
from .main.Item import Item
from .main.Log import Log
from .main.RegularUser import RegularUser
from .main.Reservation import Reservation
from .main.Trade import Trade
from .main.User import User
from .Request import Request
from .Response import Response


class Controller:
    TEXT = {"type": str, "default": "", "max": 300}
    VERSION = {"type": int, "required": True, "min": 1}
    ID = {"type": str, "required": True, "min": 1, "max": 40}
    ITEM_FIELDS = {
        "title": {"type": str, "default": "", "max": 60},
        "category": {"type": str, "default": "", "max": 20},
        "price": {"type": (str, int, float), "default": None, "nullable": True},
        "image": {"type": str, "default": "", "max": 3_000_000},
        "description": {"type": str, "default": "", "max": 1200},
        "condition": {"type": str, "default": "", "max": 30},
        "location": {"type": str, "default": "", "max": 40},
    }

    def __init__(self, database, sessions, passwords, clock, expiry, demo=False):
        self.database, self.sessions, self.passwords = database, sessions, passwords
        self.clock, self.expiry, self.demo = clock, expiry, demo

    def registerRoutes(self, application):
        for path, method, handler in (
            ("/api/account", "POST", self.handleAccount),
            ("/api/state", "GET", self.getState),
            ("/api/items", "GET", self.searchItems),
            ("/api/items/{itemId}", "GET", self.getItem),
            ("/api/items", "POST", self.handleItem),
            ("/api/reservations", "POST", self.handleReservation),
            ("/api/admin", "GET", self.queryAdmin),
            ("/api/admin", "POST", self.handleAdmin),
        ):
            application.add_api_route(path, handler, methods=[method])

    async def handleAccount(self, request: HttpRequest):
        return await self._post(request, self._account)

    async def handleItem(self, request: HttpRequest):
        return await self._post(request, self._itemAction)

    async def handleReservation(self, request: HttpRequest):
        return await self._post(request, self._reservationAction)

    async def handleAdmin(self, request: HttpRequest):
        return await self._post(request, self._adminAction)

    def getState(self, request: HttpRequest):
        return self._execute(Request(request), self._stateResult, {})

    def searchItems(self, request: HttpRequest):
        wrapped = Request(request)
        rules = {
            "q": {"type": str, "default": "", "max": 1200},
            "category": {"type": str, "default": "", "max": 20},
            "status": {"type": str, "default": "", "max": 20},
            "admin": {"type": bool, "coerce": True, "default": False},
            "minimum": {
                "type": float,
                "coerce": True,
                "nullable": True,
                "default": None,
                "min": 0,
            },
            "maximum": {
                "type": float,
                "coerce": True,
                "nullable": True,
                "default": None,
                "min": 0,
            },
            "sort": {"type": str, "default": "new", "choices": ("new", "low", "high")},
            **self._paginationRules(24),
        }
        return self._execute(
            wrapped, self._itemsResult, wrapped.validate(wrapped.getQuery(), rules)
        )

    def getItem(self, request: HttpRequest):
        wrapped = Request(request)
        return self._execute(wrapped, self._itemResult, wrapped.getPath())

    def queryAdmin(self, request: HttpRequest):
        wrapped = Request(request)
        raw = wrapped.getQuery()
        view = raw.get("view")
        BusinessException.require(view in ("logs", "statistics"), "未知管理查询", 422)
        rules = {"view": {"type": str, "required": True}}
        if view == "logs":
            rules.update(
                {
                    "actor": self.TEXT,
                    "kind": self.TEXT,
                    "start": self.TEXT,
                    "end": self.TEXT,
                    **self._paginationRules(50),
                }
            )
        else:
            rules.update(
                {
                    "start": {"type": str, "required": True, "max": 10},
                    "end": {"type": str, "required": True, "max": 10},
                }
            )
        return self._execute(wrapped, self._adminQuery, wrapped.validate(raw, rules))

    async def _post(self, native, operation):
        request = Request(native)
        data = await request.getBody()
        return await run_in_threadpool(self._execute, request, operation, data)

    def _execute(self, request, operation, data):
        # 请求状态均为局部变量，Controller 实例可安全服务并发请求。
        with self.database.transaction(write=True) as session:
            self.expiry.runOnce(session)
            now = self.clock.nowMilliseconds()
            user = self.sessions.resolveUser(session, request.getSessionToken(), now)
            response = operation(session, user, now, data, request)
            session.flush()
        return response.toHttpResponse()

    def _account(self, session, user, now, raw, request):
        action = raw.get("action")
        BusinessException.require(
            action in ("register", "login", "logout", "updateProfile"),
            "未知账号操作",
            422,
        )
        rules = {"action": {"type": str, "required": True}}
        if action in ("register", "login"):
            rules.update(
                {
                    "username": {"type": str, "required": True, "min": 2, "max": 20},
                    "password": {
                        "type": str,
                        "required": True,
                        "min": 6,
                        "max": 128,
                        "strip": False,
                    },
                }
            )
        elif action == "updateProfile":
            rules.update(
                {
                    "name": {"type": str, "required": True, "min": 1, "max": 20},
                    "department": {"type": str, "default": "", "max": 40},
                    "phone": {"type": str, "default": "", "max": 30},
                    "wechat": {"type": str, "default": "", "max": 40},
                }
            )
        data = Request.validate(raw, rules)
        if action == "register":
            BusinessException.require(
                re.fullmatch(r"[a-zA-Z0-9_\u4e00-\u9fff]{2,20}", data["username"]),
                "用户名格式不正确",
                422,
            )
            BusinessException.require(
                not self._rows(
                    session, select(User).where(User.username == data["username"])
                ),
                "用户名已被使用",
            )
            user = RegularUser(
                username=data["username"],
                name=data["username"],
                password=self.passwords.hashPassword(data["password"]),
                created_at=now,
            )
            self.database.save(session, user)
            self._log(session, user, "注册", user.id, "创建普通账号", now)
        elif action == "login":
            user = self._first(
                session, select(User).where(User.username == data["username"])
            )
            valid = self.passwords.verifyPassword(
                data["password"], user.password if user else None
            )
            BusinessException.require(
                user is not None and valid, "用户名或密码错误", 401
            )
            BusinessException.require(user.active, "账号已停用", 403)
            self._log(session, user, "登录", user.id, "建立登录会话", now)
        elif action == "logout":
            self.sessions.revokeSession(session, request.getSessionToken())
            if user:
                self._log(session, user, "退出", user.id, "撤销当前会话", now)
            return Response.success().clearSessionCookie()
        else:
            BusinessException.authenticate(user)
            user.updateProfile(data)
            self._log(session, user, "更新资料", user.id, "更新个人资料", now)
            return Response.success()
        token = self.sessions.createSession(session, user, now)
        return Response.success(
            status=201 if action == "register" else 200
        ).setSessionCookie(token)

    def _itemAction(self, session, user, now, raw, request):
        BusinessException.authenticate(user, "user")
        action = raw.get("action")
        BusinessException.require(
            action in ("save", "withdraw", "takeOffShelf"), "未知商品操作", 422
        )
        rules = {"action": {"type": str, "required": True}}
        if action == "save":
            rules.update(
                {
                    "itemId": {
                        "type": str,
                        "nullable": True,
                        "default": None,
                        "min": 1,
                        "max": 40,
                    },
                    "fields": {
                        "type": dict,
                        "required": True,
                        "schema": self.ITEM_FIELDS,
                    },
                    "submit": {"type": bool, "default": False},
                    "version": {
                        "type": int,
                        "nullable": True,
                        "default": None,
                        "min": 1,
                    },
                }
            )
        else:
            rules.update({"itemId": self.ID, "version": self.VERSION})
        data = Request.validate(raw, rules)
        if action == "save":
            itemId = data["itemId"]
            item = (
                self._get(session, Item, itemId)
                if itemId
                else Item(seller_id=user.id, created_at=now, version=0)
            )
            previousPrice = item.price
            before = {"status": item.status, "price": str(previousPrice)}
            fields = data["fields"]
            item.updateDetails(
                user, fields, data["version"] if itemId else 0, data["submit"]
            )
            if data["submit"]:
                duplicate = self._first(
                    session,
                    select(Item).where(
                        Item.seller_id == user.id,
                        Item.status == "违规下架",
                        Item.title == fields["title"],
                        Item.description == fields["description"],
                        Item.image == fields["image"],
                    ),
                )
                BusinessException.require(not duplicate, "违规商品不得原样重发")
            self.database.save(session, item)
            self._log(
                session,
                user,
                "提交审核" if data["submit"] else "保存草稿",
                item.id,
                f"{before} → 状态={item.status}, 价格={item.price}",
                now,
            )
            if previousPrice is not None and previousPrice != item.price:
                self._log(
                    session,
                    user,
                    "改价",
                    item.id,
                    f"{before['price']} → {item.price}",
                    now,
                )
            return Response.success(item.createSnapshot(), 200 if itemId else 201)
        item = self._get(session, Item, data["itemId"])
        before = item.status
        if action == "withdraw":
            item.withdrawReview(user, data["version"])
        else:
            item.takeOffShelf(user, data["version"])
        self._log(
            session,
            user,
            "撤回审核" if action == "withdraw" else "下架",
            item.id,
            f"{before} → {item.status}",
            now,
        )
        return Response.success(item.createSnapshot())

    def _reservationAction(self, session, user, now, raw, request):
        BusinessException.authenticate(user, "user")
        action = raw.get("action")
        BusinessException.require(
            action in ("create", "accept", "reject", "cancel", "confirm"),
            "未知预约操作",
            422,
        )
        rules = {"action": {"type": str, "required": True}}
        if action == "create":
            rules.update(
                {
                    "itemId": self.ID,
                    "requestId": {"type": str, "required": True, "min": 8, "max": 100},
                    "version": self.VERSION,
                }
            )
        else:
            rules["reservationId"] = self.ID
            if action in ("reject", "cancel"):
                rules["reason"] = self.TEXT
        data = Request.validate(raw, rules)
        if action == "create":
            previous = self._first(
                session,
                select(Reservation).where(
                    Reservation.buyer_id == user.id,
                    Reservation.request_id == data["requestId"],
                ),
            )
            if previous:
                BusinessException.require(
                    previous.item_id == data["itemId"], "请求编号已用于另一商品"
                )
                return Response.success(self._reservationData(previous))
            item = self._get(session, Item, data["itemId"])
            row = Reservation.create(
                user,
                item,
                self._get(session, User, item.seller_id),
                data["requestId"],
                data["version"],
                now,
            )
            self.database.save(session, row)
            self._log(
                session,
                user,
                "预约",
                row.id,
                f"商品={item.id}；在售 → 预约中；价格={row.price}",
                now,
            )
            return Response.success(self._reservationData(row), 201)
        row = self._get(session, Reservation, data["reservationId"])
        item = self._get(session, Item, row.item_id)
        before = row.status
        if action == "accept":
            row.accept(user, now)
            kind = "接受预约"
        elif action == "reject":
            row.reject(user, data["reason"], now, item)
            kind = "拒绝"
        elif action == "cancel":
            row.cancel(user, data["reason"], now, item)
            kind = "取消"
        else:
            confirmations = (row.buyer_confirmed_at, row.seller_confirmed_at)
            trade = row.confirmHandover(user, now, item)
            if confirmations == (row.buyer_confirmed_at, row.seller_confirmed_at):
                return Response.success(self._reservationData(row))
            if trade:
                self.database.save(session, trade)
            kind = "成交" if trade else "确认交接"
        self._log(
            session, user, kind, row.id, f"{before} → {row.status}；{row.reason}", now
        )
        return Response.success(self._reservationData(row))

    def _adminAction(self, session, user, now, raw, request):
        BusinessException.authenticate(user, "admin")
        action = raw.get("action")
        BusinessException.require(
            action in ("review", "removeViolation", "disableUser", "inspectUser"),
            "未知管理操作",
            422,
        )
        rules = {"action": {"type": str, "required": True}, "reason": self.TEXT}
        if action in ("review", "removeViolation"):
            rules.update({"itemId": self.ID, "version": self.VERSION})
            if action == "review":
                rules["approved"] = {"type": bool, "required": True}
        else:
            rules["userId"] = self.ID
        data = Request.validate(raw, rules)
        if action in ("review", "removeViolation"):
            item = self._get(session, Item, data["itemId"])
            before = item.status
            if action == "review":
                item.applyReview(
                    user,
                    self._get(session, User, item.seller_id),
                    data["approved"],
                    data["reason"],
                    data["version"],
                    now,
                )
                kind = "审核通过" if data["approved"] else "审核驳回"
            else:
                item.removeViolation(user, data["reason"], data["version"])
                for row in self._rows(
                    session,
                    select(Reservation).where(
                        Reservation.item_id == item.id,
                        Reservation.status.in_(Reservation.ACTIVE),
                    ),
                ):
                    row.cancelByAdmin(
                        user, "商品违规下架：" + data["reason"], now, item
                    )
                    self._log(session, None, "系统取消", row.id, row.reason, now)
                kind = "违规下架"
            self._log(
                session,
                user,
                kind,
                item.id,
                f"{before} → {item.status}；{data['reason']}",
                now,
            )
            return Response.success(item.createSnapshot())
        target = self._get(session, User, data["userId"])
        if action == "inspectUser":
            BusinessException.require(data["reason"], "必须填写核查依据", 422)
            self._log(session, user, "管理员核查", target.id, data["reason"], now)
            trades = self._rows(
                session,
                select(Trade).where(
                    or_(Trade.buyer_id == target.id, Trade.seller_id == target.id)
                ),
            )
            return Response.success(
                {
                    "user": self._userData(target, contact=True, account=True),
                    "trades": [self._tradeData(row) for row in trades],
                }
            )
        target.disable(user, data["reason"])
        self.sessions.revokeUserSessions(session, target.id)
        for item in self._rows(
            session,
            select(Item).where(
                Item.seller_id == target.id, Item.status.in_(("在售", "预约中"))
            ),
        ):
            item.takeOffShelfForDisabledSeller(user, target)
        for row in self._rows(
            session,
            select(Reservation).where(
                or_(
                    Reservation.buyer_id == target.id,
                    Reservation.seller_id == target.id,
                ),
                Reservation.status.in_(Reservation.ACTIVE),
            ),
        ):
            row.cancelByAdmin(
                user,
                "账号停用：" + data["reason"],
                now,
                self._get(session, Item, row.item_id),
            )
            self._log(session, None, "系统取消", row.id, row.reason, now)
        self._log(session, user, "账号停用", target.id, data["reason"], now)
        return Response.success()

    def _stateResult(self, session, user, now, data, request):
        return Response.success(self._state(session, user, self.demo))

    def _itemsResult(self, session, user, now, data, request):
        return Response.success(self._items(session, user, **data))

    def _itemResult(self, session, user, now, data, request):
        return Response.success(self._itemDetail(session, user, data["itemId"]))

    def _adminQuery(self, session, user, now, data, request):
        BusinessException.authenticate(user, "admin")
        values = dict(data)
        view = values.pop("view")
        if view == "logs":
            return Response.success(self._logs(session, user, **values))
        start, end = self._bounds(values["start"], values["end"])
        return Response.success(self.database.statistics(session, start, end))

    @staticmethod
    def _paginationRules(defaultSize):
        return {
            "page": {"type": int, "coerce": True, "default": 1, "min": 1},
            "size": {
                "type": int,
                "coerce": True,
                "default": defaultSize,
                "min": 1,
                "max": 100,
            },
        }

    def _get(self, session, model, key):
        row = self.database.get(session, model, key)
        BusinessException.require(row is not None, "记录不存在", 404)
        return row

    def _rows(self, session, statement):
        return self.database.query(session, statement)["rows"]

    def _first(self, session, statement):
        rows = self._rows(session, statement.limit(1))
        return rows[0] if rows else None

    def _log(self, session, user, kind, target, detail, now, result="成功"):
        self.database.save(
            session, Log.createEntry(user, kind, target, detail, now, result)
        )

    def _itemData(self, row):
        return row.createSnapshot()

    def _paginated(self, session, statement, serializer, page=1, size=24):
        result = self.database.query(
            session, statement, options={"page": page, "size": size}
        )
        result["rows"] = [serializer(row) for row in result["rows"]]
        return result

    def _userData(self, row, *, contact=False, account=False):
        result = {
            "id": row.id,
            "name": row.name,
            "department": row.department,
            "role": row.role,
            "active": row.active,
        }
        if account:
            result.update(
                username=row.username, reason=row.reason, createdAt=row.created_at
            )
        if contact:
            result.update(phone=row.phone, wechat=row.wechat)
        return result

    def _reservationData(self, row):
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

    def _tradeData(self, row):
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

    def _logData(self, row):
        return {
            "id": row.id,
            "actorId": row.actor_id,
            "at": row.at,
            "type": row.type,
            "targetId": row.target_id,
            "detail": row.detail,
            "result": row.result,
        }

    def _state(self, session, user, demo=False):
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
        result["user"] = self._userData(user, contact=True, account=True)
        reservations = self._rows(
            session,
            select(Reservation)
            .where(
                or_(Reservation.buyer_id == user.id, Reservation.seller_id == user.id)
            )
            .order_by(Reservation.created_at.desc()),
        )
        trades = self._rows(
            session,
            select(Trade)
            .where(or_(Trade.buyer_id == user.id, Trade.seller_id == user.id))
            .order_by(Trade.completed_at.desc()),
        )
        result["reservations"] = [self._reservationData(row) for row in reservations]
        result["trades"] = [self._tradeData(row) for row in trades]
        accessible = select(Item).where(Item.seller_id == user.id)
        if user.role == "admin":
            accessible = select(Item).where(Item.status == "待审")
        rows = {row.id: self._itemData(row) for row in self._rows(session, accessible)}
        for reservation in reservations:
            if reservation.item_id not in rows:
                item = self._get(session, Item, reservation.item_id)
                rows[item.id] = {
                    **reservation.snapshot,
                    "status": item.status,
                    "version": item.version,
                }
        result["items"] = list(rows.values())
        visible_ids = {user.id} | {item["sellerId"] for item in rows.values()}
        contacts = {user.id}
        for row in reservations:
            visible_ids.update((row.buyer_id, row.seller_id))
            if row.status in ("已确认", "已完成"):
                contacts.update((row.buyer_id, row.seller_id))
        users = (
            select(User)
            if user.role == "admin"
            else select(User).where(User.id.in_(visible_ids))
        )
        result["users"] = [
            self._userData(
                row,
                contact=row.id in contacts,
                account=row.id == user.id or user.role == "admin",
            )
            for row in self._rows(session, users)
        ]
        return result

    def _itemDetail(self, session, user, item_id):
        item = self._get(session, Item, item_id)
        data = self._itemData(item)
        if item.status != "在售" and (
            not (user and (user.role == "admin" or item.seller_id == user.id))
        ):
            BusinessException.authenticate(user)
            history = self._first(
                session,
                select(Reservation)
                .where(Reservation.item_id == item_id, Reservation.buyer_id == user.id)
                .order_by(Reservation.created_at.desc()),
            )
            BusinessException.require(history, "无权查看该商品", 403)
            data = {**history.snapshot, "status": item.status, "version": item.version}
        return {
            "item": data,
            "seller": self._userData(self._get(session, User, item.seller_id)),
        }

    def _items(
        self,
        session,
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
            BusinessException.authenticate(user, "admin")
            if status:
                statement = statement.where(Item.status == status)
        else:
            statement = statement.where(Item.status == "在售")
        if q:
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
        BusinessException.require(
            minimum is None or maximum is None or minimum <= maximum,
            "价格区间不正确",
            422,
        )
        order = {
            "new": Item.published_at.desc(),
            "low": Item.price.asc(),
            "high": Item.price.desc(),
        }
        statement = statement.order_by(order.get(sort, order["new"]), Item.id)
        return self._paginated(session, statement, self._itemData, page, size)

    def _bounds(self, start, end):
        try:
            first, last = (date.fromisoformat(start), date.fromisoformat(end))
            BusinessException.require(first <= last, "开始日期不能晚于结束日期", 422)
            zone = ZoneInfo("Asia/Shanghai")
            return (
                int(datetime.combine(first, time.min, zone).timestamp() * 1000),
                int(
                    datetime.combine(
                        last + timedelta(days=1), time.min, zone
                    ).timestamp()
                    * 1000
                ),
            )
        except (ValueError, OverflowError):
            raise BusinessException("日期格式不正确", 422) from None

    def _logs(
        self, session, user, *, actor="", kind="", start="", end="", page=1, size=50
    ):
        BusinessException.authenticate(user, "admin")
        statement = select(Log)
        if actor:
            statement = statement.where(Log.actor_id == actor)
        if kind:
            statement = statement.where(Log.type == kind)
        if start or end:
            lower, upper = self._bounds(start or "1970-01-01", end or "9998-12-31")
            statement = statement.where(Log.at >= lower, Log.at < upper)
        result = self._paginated(
            session,
            statement.order_by(Log.at.desc(), Log.id),
            self._logData,
            page,
            size,
        )
        result["types"] = list(
            self._rows(session, select(Log.type).distinct().order_by(Log.type))
        )
        return result
