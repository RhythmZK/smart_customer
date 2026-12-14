"""
@Author:蒋zk
@Time:2026/12/13
@Desc:
"""
from typing import List, Any

from fastapi import HTTPException,status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from atguigu.app.schemas import ReplyMessageRequest
from atguigu.app.services.realtime import RealTimeService
from atguigu.common.utils import get_uid, get_utcnow
from atguigu.models.enums import HandoffStatus, ConversationMode, MessageRole
from atguigu.models.models import Handoff, Conversation, Message


class AdminService:
    def __init__(self, session:AsyncSession):
        self._session = session
        self.realtime_service = RealTimeService(session)

    async def create_handoff(self,conversation:Conversation,summary:str):
        handoff = Handoff(
            conversation_id=conversation.id,
            user_id=conversation.user_id,
            summary=summary,
            status=HandoffStatus.WAITING
        )

        self._session.add(handoff)

    async def get_handoffs(self) -> List[Handoff]:
        """
        获取所有未完成的工单
        :return:
        """
        handoffs = (await self._session.scalars(select(Handoff).where(Handoff.status != HandoffStatus.RESOLVE))).all()

        return list(handoffs)

    async def get_handoffs_messages(self,handoff_id:str) -> dict[str, Any]:
        """
        获取工单关联会话的全部消息
        :return:
        """

        stmt = (select(Message).on(Handoff, Handoff.conversation_id == Message.conversation_id)
                .where(Handoff.id == handoff_id))

        messages = (await self._session.scalars(stmt)).all()

        return {"messages": messages}


    async def accept_handoff(self,
                             handoff_id:str,
                             staff_id:str):
        """
        客服接单
        1. 修改工单状态 WAITING->ACTIVE
        2. 修改会话状态 QUEUED->HUMAN
        :param handoff_id:
        :return:
        """
        # 查找对应工单、会话对象
        handoff,conversation = self._get_handoff_and_conversation(handoff_id)

        # 如果工单已经被接入了
        if handoff.status != HandoffStatus.WAITING:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="该工单已被其他客服接入")

        # 修改工单和会话状态,写入staff_id
        handoff.status = HandoffStatus.ACTIVE
        handoff.staff_id = staff_id
        conversation.status = ConversationMode.HUMAN

        # 保存客服接入工单的提示语句
        self._save_human_reply(conversation,f"人工客服{staff_id}已接入当前会话")

        self._session.commit()


    async def reply_messages(self,
                             handoff_id:str,
                             payload:ReplyMessageRequest
                             ):
        """
        客服回复消息，消息由前端的payload携带，需要写入到Message表和RealtimeEvent
        :param handoff_id:
        :return:
        """
        # 拿到回复的文本部分
        reply_content = payload.text

        # 查询到对应会话
        _,conversation = self._get_handoff_and_conversation(handoff_id)

        # 保存回复
        self._save_human_reply(conversation,reply_content)

        self._session.commit()

    async def resolve_handoff(self,
                              handoff_id:str):

        """
        修改工单状态
        给用户结束语
        :param handoff_id:
        :return:
        """
        handoff,conversation = self._get_handoff_and_conversation(handoff_id)

        handoff.status = HandoffStatus.RESOLVE

        conversation.status = ConversationMode.AI

        self._save_human_reply(conversation,reply_content="人工客服已结束服务，将转接AI客服继续为您服务")

        self._session.commit()

    async def get_metrics(self,
                          handoff_id:str,
                          ):
        """
        获取四项指标：`conversations`（会话总数）、`handoffs`（工单总数）、`queued`（排队中的会话数）、`human`（人工服务中的会话数）
        :param handoff:
        :return:
        """
        # 查询会话总数

        metrics = {
            # "conversations":self._get_count(conversation.id,Conversation.id == handoff.conversation_id),
            # "handoffs": self._get_count(handoff.id, Handoff.conversation_id == handoff.conversation_id),
            "conversations": self._get_count(Conversation.id),
            "handoffs": self._get_count(Handoff.id),
            "queued":self._get_count(Conversation.id,Conversation.mode == ConversationMode.QUEUED),
            "human":self._get_count(Conversation.id,Conversation.mode == ConversationMode.HUMAN)
        }

        return metrics

    async def _get_handoff_and_conversation(self,
                                      handoff_id:str) -> tuple[Handoff,Conversation]:

        handoff = await self._session.scalar(select(Handoff).where(Handoff.id == handoff_id))

        conversation = await self._session.scalar(select(Conversation).where(Conversation.id == handoff.conversation_id))

        return handoff,conversation

    async def _save_human_reply(self,
                                conversation: Conversation,
                                reply_content: str):
        """
        保存客服接入的【提示语】，服务中的【回复】，结束工单的【结束语】，到Message表中
        保存实时事件到RealtimeEvent表中
        :param conversation:
        :param reply_content:
        :return:
        """


        # 将消息写入Message表中
        message = Message(
            message_id = get_uid("msg"),
            conversation_id = conversation.id,
            role=MessageRole.HUMAN,
            message_type="text",
            content={"text":reply_content},
        )

        self._session.add(message)

        conversation.last_active_at = get_utcnow()

        # 将实时事件写入RealtimeEvent表中
        self.realtime_service.add_event(message,conversation,notify_user=True)

    async def _get_count(self,
                         col: Any,
                         *expression: Any):
        """
        根据输入的列名和表达式，返回符合条件的行的个数
        :param col:
        :param expression:
        :return:
        """
        return self._session.scalar(select(func.count(col)).where(*expression))