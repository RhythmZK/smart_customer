"""
有状态的组件：类
无状态的组件：方法
"""
from datetime import timedelta
from typing import Any

from sqlalchemy import select, func

from atguigu.app.schemas import ChatMessageRequest
from atguigu.app.services.admin import AdminService
from atguigu.app.services.realtime import RealTimeService
from atguigu.common.settings import get_settings
from atguigu.common.utils import get_utcnow, get_uid
from atguigu.models.enums import ConversationMode, TurnStatus, MessageRole
from atguigu.models.models import Message, Conversation, ConversationTurn


class ChatService:

    def __init__(self,session):
        self._session = session
        self.settings = get_settings()
        self.realtime_service = RealTimeService(session)
        self.admin_service = AdminService(session)

    async def get_chat_history(self,user_id:str) ->dict[str,Any]:
        """
                职责：返回全量历史消息以及恢复当前的会话模式
                {
                 "conversation_id":str 当前用户活跃的会话ID
                 "conversation_mode": str 当前用户活跃会话的模式（恢复当前的会话模式）
                 "messages":[] 当前用户所有会话下的消息    (返回全量历史消息)
                }
                :return:
                """
        # 查询当前用户的全部历史消息，包括当前会话和历史已关闭的会话
        stmt = select(Message).join(Conversation, Message.conversation_id==Conversation.id).where(
            Conversation.user_id == user_id
        ).order_by(Message.id)

        messages = (await self._session.scalars(stmt)).all()

        # 获取当前活跃会话
        current_conversation = await self._get_create_conversation(user_id)

        # _get_create_conversation中没有commit，这里需要手动加个commit
        await self._session.commit()

        return {
                 "conversation_id":current_conversation.id, #当前用户活跃的会话ID
                 "conversation_mode": current_conversation.mode, #当前用户活跃会话的模式（恢复当前的会话模式）
                 "messages":[
                     {
                         # 过滤一下前端要的字段
                         "conversation_id":Conversation.id,
                         "role":message.role,
                         "content":message.content,
                     }
                     for message in messages
                 ] #当前用户所有会话下的消息
                }


    async def process_chat(self,user_id:str,payload:ChatMessageRequest):
        """
        处理对话聊天的逻辑
        :return:
        """
        # 1. message去重(对比pyload中的message_id和数据库中的message_id)
        ## 查询语句
        stmt = select(Message).where(Message.message_id == payload.message_id)

        ## 在数据库进行查询
        exist = await self._session.scalar(stmt)

        ## 重复，
        if exist:
            return

        # 2.库中不存在对应消息,匹配或创造一个message对应的会话（活跃）
        conversation = await self._get_create_conversation(user_id)

        # 3. 将message落库
        message = Message(
            message_id=payload.message_id,
            conversation_id=conversation.id,
            role="USER",
            message_type=payload.type,
            content=payload.content,
            # created_at=get_utcnow(),
        )
        self._session.add(message)

        # 更新会话最后改动时间
        conversation.last_active_at = get_utcnow()

        # 根据会话模式进行分流（AI或客服处理）
        if conversation.mode == ConversationMode.AI:
            # 将conversation加入轮次表中
            await self._create_turn(message.id,conversation.id)
        else:
            # 状态为QUEUED/HUMAN，交给人工客服
            self.realtime_service.add_event(message,conversation,notify_staff=True)

        await self._session.commit()

    async def _get_create_conversation(self,user_id:str) -> Conversation:
        # 查询是否有对应的活跃的会话
        stmt = (select(Conversation).
                where(Conversation.user_id == user_id,Conversation.mode != ConversationMode.CLOSED))

        conversation = await self._session.scalar(stmt)
        if conversation:
            timeout = timedelta(minutes=get_settings().conversation_idle_timeout_minutes)
            # 会话模式为AI且超时，关闭该会话
            if conversation.mode == ConversationMode.AI and get_utcnow() - conversation.last_active_at > timeout:
                conversation.mode = ConversationMode.CLOSED
            else:
                return conversation

        # 需要重新创建一个AI对话
        conversation = Conversation(id=get_uid("conv"),user_id=user_id,mode=ConversationMode.AI,started_at=get_utcnow(),last_active_at=get_utcnow())

        # 将新创建的会话写入库中
        self._session.add(conversation)

        return conversation

    async def _create_turn(self,message_id:str,conversation_id:str) ->ConversationTurn:
        # 查询是否存在对应的会话轮次
        stmt = select(ConversationTurn).where(ConversationTurn.conversation_id == conversation_id)

        # 执行语句
        turn = await self._session.scalar(stmt)

        if not turn:
            turn = ConversationTurn(
                conversation_id=conversation_id,
                status=TurnStatus.COLLECTING,
                snapshot_message_id = message_id,
                collect_until=get_utcnow()+ timedelta(milliseconds=self.settings.message_merge_delay_ms)
            )

            self._session.add(turn)

        return turn

    async def claim_turn_build_payload(self) -> tuple[ConversationTurn,dict[str,Any],str]:
        """
        职责：领取轮次,并且构建二阶段的载荷数据
        返回值：1. 领取到的轮次，2.构建二阶段调用ai-service需要的载荷数据 3. 返回user_id
        :return:
        """
        # 筛选到期轮次，获取最早到期的轮次
        stmt = select(ConversationTurn).where(
            ConversationTurn.collect_until <= get_utcnow(),
            ConversationTurn.status == TurnStatus.COLLECTING,
        ).order_by(ConversationTurn.created_at)

        claimed_turn = await self._session.scalar(stmt)

        if claimed_turn is None:
            return None

        ## 找到轮次对应的会话
        conversation = await self._session.scalar(select(Conversation).where(Conversation.id == claimed_turn.conversation_id))

        # 变更快照，将查询到的到期轮次状态修改为RUNNING，递增尝试次数，
        claimed_turn.status = TurnStatus.RUNNING
        claimed_turn.attempts += 1
        claimed_turn.snapshot_message_id = self._get_lastest_message_id(conversation)

        # 封装要交给ai-service的载荷payload
        payload:dict[str,Any] = await self._build_request_payload(conversation.id,claimed_turn)

        return claimed_turn,payload,str(conversation.user_id)


    async def _get_lastest_message_id(self,conversation:Conversation) -> str:
        """
        返回当前会话下最新的用户的消息id
        :param conversation:
        :return:
        """
        stmt = select(func.max(Message.id)).where(Message.conversation_id == conversation.id)

        lastest_message_id = await self._session.scalar(stmt)

        return lastest_message_id

    async def _build_request_payload(self,
                                     conversation_id:str,
                                     claimed_turn:ConversationTurn
                                     )->dict[str,Any]:
        """
        职责： 构建三部分数据
        {
         "conversation_id": conversation_id,
         "current_messages":[], 当前会话轮次中的消息
         "history_messages":[] 最多取最近历史30条消息
         }
        :return:
        """
        # 当前会话轮次中的消息,上界为上一轮轮次的最新message_id，下界为当前轮次的snapshot_message_id
        # 查询上界的Message.id
        current_message_stmt = select(func.max(Message.id)).where(
            Message.conversation_id == conversation_id,
            Message.role != MessageRole.USER,
            Message.id < claimed_turn.snapshot_message_id
        )

        no_user_lastest_message_id = await self._session.scalar(current_message_stmt) or 0

        # 查询当前轮次中的消息
        current_turn_messages_stmt = select(Message).where(
            Message.conversation_id == conversation_id,
            Message.role == MessageRole.USER,
            Message.id <= claimed_turn.snapshot_message_id,
            Message.id > no_user_lastest_message_id
        )

        current_turn_messages = await (self._session.scalars(current_turn_messages_stmt)).all()

        # 查询当前会话的最近历史消息（最多30条），下界是上一轮查询中的上界
        history_messages_stmt = select(Message).where(
            Message.conversation_id == conversation_id,
            Message.id < current_turn_messages[0].id,
        ).order_by(Message.id.desc()).limit(30)

        history_messages = await (self._session.scalars(history_messages_stmt)).all()

        # 过滤掉部分字段
        return {
            "conversation_id": conversation_id,
            # role确定为USER
            "current_messages":[
                {
                    "type":current_message.type,
                    "content":current_message.content,
                }
                for current_message in current_turn_messages
            ],
            "history_messages":[
                {
                    "role":history_message.role,
                    "type": history_message.type,
                    "content": history_message.content,
                }
                for history_message in history_messages
            ]
        }


    async def finish_turn(self,
                          claimed_turn: ConversationTurn,
                          ai_result: dict[str,Any] | None,
                          error: Exception | None) -> bool:
        """
        1.判断用户是否插话
        2.ai是否正确返回
        :return:
        """

        # 判断当前会话的最新消息id和快照id是否相同
        ## 查询当前会话的最新消息id

        conversation = await self._session.scalar(select(Conversation).where(Conversation.id == claimed_turn.conversation_id))

        lastest_message_id = self._get_lastest_message_id(conversation)

        # id不相同，用户插话
        if lastest_message_id != claimed_turn.snapshot_message_id:
            ## 修改轮次状态
            conversation.mode = TurnStatus.SUPERSEDED

            await self._session.commit()

            return

        # id相同，如果报错
        if error is not None:
            # 查看是否已经重试了三次
            if claimed_turn.attempts >= get_settings().ai_worker_max_attempts:
                # 转人工兜底
                ## 创建表单
                self.admin_service.create_handoff(conversation,summary="AI 服务多次调用异常，系统自动降级转接人工客服")
                ## 改变会话模式
                conversation.mode = ConversationMode.QUEUED
                ## 给用户一次回复并保存起来
                self._save_ai_reply({"text": "当前智能助手正忙，已自动为您转接人工客服处理，请稍候"},conversation)
            else:

                claimed_turn.status = TurnStatus.COLLECTING

                claimed_turn.collect_until = get_utcnow() + timedelta(seconds=get_settings().ai_worker_retry_delay_seconds)

            await self._session.commit()
            return

        # id相同，正常返回ai_result没报错
        conversation.mode = TurnStatus.COMPLETED
        ## 如果回复是需要转人工，创建工单
        if ai_result["reply_type"] == "REQUEST_HANDOFF":
            self.admin_service.create_handoff(conversation, summary="当前智能助手正忙，已自动为您转接人工客服处理，请稍候。")

        # 保存ai回复
        self._save_ai_reply(ai_result,conversation)


    async def _save_ai_reply(self,
                             ai_result:dict[str,Any],
                             conversation:Conversation):

        """
        如果需要转接人工，则需要向message和realtime_event的用户端和客服端推送
        如果不需要，message+realtime_event的用户端推送
        """

        # message都需要存
        message = Message(
            messgae_id = get_uid("msg"),
            conversation_id = conversation.id,
            role = MessageRole.AI,
            message_type="text",
            content=ai_result,
        )

        self._session.add(message)

        self.realtime_service.add_event(message,
                                        conversation,
                                        notify_user=True,
                                        notify_staff= conversation.mode == ConversationMode.QUEUED)

