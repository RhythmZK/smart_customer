"""
@Author:蒋zk
@Time:2026/12/10
@Desc:
"""
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from atguigu.app.schemas import CurrentUser
from atguigu.app.services.admin import AdminService
from atguigu.app.services.auth import authorize_user
from atguigu.app.services.chat import ChatService
from atguigu.infrastructure.db import get_async_session

AsyncSessionDep = Annotated[AsyncSession, Depends(get_async_session)]


# 获取用户角色
def get_user_role(authorization: Annotated[str | None, Header()] = None)->CurrentUser:
    return authorize_user(authorization,"user")

UserRoleDep = Annotated[CurrentUser,Depends(get_user_role)]

# 获取客服角色
def get_staff_role(authorization: Annotated[str | None, Header()] = None)->CurrentUser:
    return authorize_user(authorization,"staff")

StaffRoleDep = Annotated[CurrentUser,Depends(get_staff_role)]

# 获取管理员角色
def get_admin_role(authorization: Annotated[str | None, Header()] = None)->CurrentUser:
    return authorize_user(authorization,"admin")

AdminRoleDep = Annotated[CurrentUser,Depends(get_admin_role)]


# 构建ChatService的依赖注入
def get_chat_service(session: AsyncSessionDep) -> ChatService:
    return ChatService(session)

ChatServiceDep = Annotated[ChatService, Depends(get_chat_service)]


# 构建AdminService的依赖注入
def get_admin_service(session: AsyncSessionDep) -> AdminService:
    return AdminService(session)

AdminServiceDep = Annotated[AdminService, Depends(get_admin_service)]