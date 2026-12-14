"""
@Author:蒋zk
@Time:2026/12/9
@Desc:
"""
from IPython.core import payload
from fastapi import APIRouter,status

from atguigu.app.depencies import ChatServiceDep, UserRoleDep
from atguigu.app.schemas import ChatMessageRequest

router = APIRouter(prefix="/api/v1",tags=["对话聊天、加载历史对话路由"])
"""
路由层：
1.接客户端发送的数据
2.调用逻辑处理
3.将处理后的结果返回给客户端
"""


@router.post("/chat/messages",status_code=status.HTTP_204_NO_CONTENT)
async def chat_endpoint(
        char_service: ChatServiceDep,
        user_role_info: UserRoleDep,
        payload:ChatMessageRequest
):
    # 1. 接收客户端的数据

    # 2. 调用service组件进行逻辑处理
    # 实例化chat_service
    await char_service.process_chat(user_role_info.user_id,payload)


@router.get("/chat/history")
async def history_endpoint(
        chat_service: ChatServiceDep,
        user_role_info: UserRoleDep,
):
    await chat_service.get_chat_history(user_role_info.user_id)
