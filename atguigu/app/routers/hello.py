"""
@Author:蒋zk
@Time:2026/12/9
@Desc:
"""
from fastapi import APIRouter

from atguigu.infrastructure.db import session_factory

router = APIRouter(tags=["测试使用后"])

@router.get("/hello")
def hello_world():
    return {"message":"Hello World"}

@router.get("/get_db")
async def get_db():
    async with session_factory() as session:
        yield session