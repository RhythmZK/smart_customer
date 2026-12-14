"""
创建和管理FastAPI实例对象
"""
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from atguigu.app.routers import chat, admin
from atguigu.common.settings import get_settings

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# app.include_router(hello.router)
app.include_router(chat.router)

app.include_router(admin.router)


