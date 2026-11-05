"""Web 服务器导入入口；数据库初始化由应用生命周期自动执行。"""

from .ApiApplication import ApiApplication

app = ApiApplication().build()
