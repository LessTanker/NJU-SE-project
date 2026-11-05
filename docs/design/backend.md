# 后端结构与接口

后端使用 Python、FastAPI 和 SQLAlchemy。每个业务类独占同名文件，类名采用大驼峰，方法采用小驼峰。

## 职责

- `ApiApplication` 负责依赖组装、HTTP 公共配置、异常处理及启动和关闭。
- `Controller` 负责八个 HTTP 入口，在一个事务内加载对象、调用业务方法、保存结果和日志。
- `Database` 负责数据库初始化、连接、事务及数据访问。没有额外的 Service 或 Repository 层。
- `Request` 统一读取输入、执行字段白名单和类型校验；`Response` 统一封装输出及登录 Cookie。
- `main` 中的类负责业务规则，不依赖 HTTP 或数据库连接。只有 `RegularUser`、`Admin` 继承 `User`。
- `OrmMapping` 使用命令式映射，使业务类无需继承公共 ORM 基类。两个用户子类共用 `users` 表，以 `role` 判别。
- `ReservationExpiryTask` 定期执行 `Reservation.expire()`，同时清理过期登录会话。请求处理也在事务内检查超时预约。

`User.can()` 定义权限契约，角色子类实现权限判断。编辑、审核等行为直接调用 `Item`；接受预约、交接等行为直接调用 `Reservation`，不再由角色子类重复包装。

## 八个业务接口

| 方法 | 路径 | 参数或操作 |
|---|---|---|
| POST | `/api/account` | `action`: `register`、`login`、`logout`、`updateProfile` |
| GET | `/api/state` | 当前用户及其有权查看的商品、预约、成交 |
| GET | `/api/items` | `q`、`category`、`minimum`、`maximum`、`sort`、`page`、`size`；管理员可使用 `admin=true`、`status` |
| GET | `/api/items/{itemId}` | 商品详情；非在售商品按访问者权限过滤 |
| POST | `/api/items` | `action`: `save`、`withdraw`、`takeOffShelf` |
| POST | `/api/reservations` | `action`: `create`、`accept`、`reject`、`cancel`、`confirm` |
| GET | `/api/admin` | `view=logs` 或 `view=statistics` |
| POST | `/api/admin` | `action`: `review`、`removeViolation`、`disableUser`、`inspectUser` |

### 请求正文

所有 POST 请求均使用 JSON，并带 `X-Requested-With: campus-web`。身份凭据通过 HttpOnly Cookie 传递。

| 操作 | 除 `action` 外的字段 |
|---|---|
| `register`、`login` | `username`、`password` |
| `logout` | 无 |
| `updateProfile` | `name`；可选 `department`、`phone`、`wechat` |
| `save` | `fields`；可选 `itemId`、`submit`、`version` |
| `withdraw`、`takeOffShelf` | `itemId`、`version` |
| 预约 `create` | `itemId`、`requestId`、`version` |
| 预约 `accept`、`confirm` | `reservationId` |
| 预约 `reject`、`cancel` | `reservationId`；可选 `reason` |
| `review` | `itemId`、`version`、`approved`；驳回时必填 `reason` |
| `removeViolation` | `itemId`、`version`、`reason` |
| `disableUser`、`inspectUser` | `userId`、`reason` |

`fields` 只接受 `title`、`category`、`price`、`image`、`description`、`condition`、`location`。编辑已有商品必须携带最新 `version`；创建时不需要。`submit=true` 表示提交审核，否则保存草稿。服务端拒绝额外字段及未知操作。

日志查询支持 `actor`、`kind`、`start`、`end`、`page`、`size`。统计查询要求 `start`、`end`，格式为 `YYYY-MM-DD`，按上海时区包含起止日期。

### 响应

成功：`{"ok": true, "data": ...}`。

分页的 `data`：`{"rows": [...], "total": 10, "page": 1, "size": 24}`。

失败：`{"ok": false, "error": {"code": "CONFLICT", "message": "..."}}`，同时使用相应 HTTP 状态码。

密码摘要、登录凭据不会出现在业务响应中。联系方式在个人资料、已接受预约的参与者数据或记录核查依据的管理员查询中返回。

## 事务与初始化

Controller 和后台任务通过 `Database.transaction()` 获取同一会话，所有关联修改一次提交。写事务沿用原 PostgreSQL advisory lock 或 SQLite `BEGIN IMMEDIATE`。预约请求标识、有效预约唯一索引、成交唯一约束和日志只追加触发器均保留。

`asgi.py` 导出应用对象。数据库迁移在应用启动时自动执行；`DEMO_MODE=true` 时只为无用户的空库加载演示数据，不覆盖已有业务记录。迁移和演示数据仍位于 `src/database/`。不再提供 `app.cli` 或管理命令入口。现有启动脚本已改为导入 `app.asgi:app`。

## 验证

后端测试位于 `src/backend/tests`，使用 Python 标准库 unittest。接口测试直接驱动真实 ASGI 应用，不需要额外 HTTP 客户端或占用网络端口。领域测试覆盖业务边界，数据库测试覆盖事务、约束、用户继承映射和重复初始化。

在 `src/backend` 下运行测试：`.venv/Scripts/python.exe -m unittest discover -s tests -p 'Test*.py' -v`。

默认执行 SQLite 和领域/HTTP 测试；显式配置 `POSTGRES_TEST_URL` 后还会执行 PostgreSQL 集成测试。该测试创建独立的随机 schema，结束时清理，不使用现有业务表。连接账号需要创建 schema 的权限。
