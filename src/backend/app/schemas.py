"""仅接受明确列出的输入字段，拒绝客户端指定角色、卖家或成交状态。"""

from pydantic import BaseModel, ConfigDict, Field


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Credentials(Input):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=2, max_length=20)
    password: str = Field(min_length=6, max_length=128)


class Profile(Input):
    name: str = Field(min_length=1, max_length=20)
    department: str = Field(default="", max_length=40)
    phone: str = Field(default="", max_length=30)
    wechat: str = Field(default="", max_length=40)


class ItemFields(Input):
    title: str = Field(default="", max_length=60)
    category: str = Field(default="", max_length=20)
    price: str | int | float | None = None
    image: str = Field(default="", max_length=3_000_000)
    description: str = Field(default="", max_length=1200)
    condition: str = Field(default="", max_length=30)
    location: str = Field(default="", max_length=40)


class SaveItem(Input):
    fields: ItemFields
    submit: bool = False
    version: int | None = None


class ItemAction(Input):
    version: int
    reason: str = Field(default="", max_length=300)
    approved: bool | None = None


class Reserve(Input):
    requestId: str = Field(min_length=8, max_length=100)
    version: int


class Reason(Input):
    reason: str = Field(default="", max_length=300)
