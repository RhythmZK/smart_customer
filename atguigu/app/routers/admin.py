"""
@Author:蒋zk
@Time:2026/12/14
@Desc:
"""
from typing import Any

from fastapi import APIRouter,status

from atguigu.app.depencies import AdminServiceDep, StaffRoleDep
from atguigu.app.schemas import ReplyMessageRequest

router = APIRouter(prefix="/api/v1",tags=["管理员以及客服工作台对应的路由"])

@router.get("/handoffs",description="查询未完成的工单")
async def get_handoffs_endpoint(admin_service:AdminServiceDep,
                                _:StaffRoleDep):
    """
    查询所有未完成的工单(WAITING,ACTIVE)
    :return:
    """
    return await admin_service.get_handoffs()

@router.get("/handoffs/{handoff_id}/messages",description="查询工单会话关联消息")
async def get_handoffs_message_endpoint(handoff_id: str,
                                        admin_service:AdminServiceDep,
                                        _:StaffRoleDep):
    """
    查询工单关联会话的全部消息
    :param handoff_id:
    :return:
    """
    return await admin_service.get_handoffs_messages(handoff_id)

@router.post("handoffs/{handoff_id}/accept",description="接管工单",status_code=status.HTTP_204_NO_CONTENT)
async def accept_handoff_endpoint(handoff_id: str,
                                  admin_service:AdminServiceDep,
                                  staff_role_info:StaffRoleDep):
    """
    客服接管工单
    :param handoff_id:
    :param admin_service:
    :return:
    """
    await admin_service.accept_handoff(handoff_id,staff_role_info.user_id)

@router.post("/handoffs/{handoff_id}/messages",description="客服回复",status_code=status.HTTP_204_NO_CONTENT)
async def reply_messages_endpoint(handoff_id: str,
                                  admin_service:AdminServiceDep,
                                  _:StaffRoleDep,
                                  payload:ReplyMessageRequest
                                 ):
    await admin_service.reply_messages(handoff_id,payload)

@router.post("/handoffs/{handoff_id}/resolve",description="客服结束工单",status_code=status.HTTP_204_NO_CONTENT)
async def resolve_handoff_endpoint(handoff_id: str,
                                   admin_service: AdminServiceDep,
                                   _: StaffRoleDep,
                                   ):
    await admin_service.resolve_handoff(handoff_id)


@router.get("/admin/metrics",description="获取`conversations`（会话总数）、`handoffs`（工单总数）、`queued`（排队中的会话数）、`human`（人工服务中的会话数）四项指标")
async def get_metrics_endpoint(handoff_id:str,
                               admin_service:AdminServiceDep,
                               _:StaffRoleDep)->dict[str,Any]:

    return admin_service.get_metrics(handoff_id)