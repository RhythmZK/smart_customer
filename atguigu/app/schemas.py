"""
@Author:蒋zk
@Time:2026/12/10
@Desc:
"""
from typing import Literal, Any

from pydantic import BaseModel


class CurrentUser(BaseModel):
    user_id: str
    role: Literal["user", "staff", "admin"] = "user"


class ChatMessageRequest(BaseModel):
    message_id: str
    type: str
    content: dict[str, Any]

class ReplyMessageRequest(BaseModel):
    text: str