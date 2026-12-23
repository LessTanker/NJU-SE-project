# 南小闲plus

校园二手交易系统。

## 目录

```text
src/frontend/   前端
src/backend/    后端
src/database/   数据库迁移与初始数据
docs/           需求与设计文档
start.ps1       本地启动脚本
```

## 启动

在本工作区根目录执行：

```powershell
.\start.ps1 -Demo
```

访问 <http://127.0.0.1:8000/>。

演示账号：`lin`、`chen`、`zhou`、`admin`，密码均为 `demo123`。

## 独立 HTTP API

`src/backend/app/api/v1/` 负责路由与输入校验，`app/services/` 处理账号和商品业务，`app/repositories/` 负责 SQLite 存取。此入口使用 Bearer 令牌，数据与网站演示环境隔离。

在 `src/backend/` 下使用已安装项目依赖的 Python 3.12 环境运行以下命令。

```powershell
$env:COURSE_BOOTSTRAP_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(32))"
$env:MARKET_DATA_DIR = Join-Path $env:LOCALAPPDATA "campus-market"
python -m app.api.v1
```

访问 `GET http://127.0.0.1:8080/v1/ready` 检查状态。空库只建表，首次调用 `POST /v1/bootstrap` 时用环境变量中的令牌进行 Bearer 认证。后续请求使用登录返回的访问令牌。

### 离线镜像

在同一目录执行 `python scripts/prepare_offline.py`，根据 `uv.lock` 下载并校验 Linux x86_64 依赖。可用 `--output <目录>` 生成包含源码和 Dockerfile 的独立构建目录。准备好 `python:3.12-slim` 基础镜像后可离线构建。

```powershell
docker build --platform linux/amd64 --network=none --pull=false -t market:v1 .
docker run --rm -p 127.0.0.1:8080:8080 -v market-api-data:/data -e COURSE_BOOTSTRAP_TOKEN market:v1
```

### 本地集成测试

端口 8080 空闲时，在 `src/backend/` 执行 `python tests/integration/TestPublicApi.py`。测试自行启动服务并使用独立临时库，覆盖身份验证、角色变更、商品读写、并发请求及重启后的持久化。
