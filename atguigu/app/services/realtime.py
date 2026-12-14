"""
@Author:蒋zk
@Time:2026/12/11
@Desc:
"""
from atguigu.models.models import Message, Conversation, RealtimeEvent

class RealTimeService:
    def __init__(self,session):
        self._session = session

    def add_event(
        self,
        message:Message,
        conversation:Conversation,
        *,
        notify_user:bool = False,
        notify_staff:bool = False,
    ):
    # 目标通道，这realtime要给谁看
        target_channels = []
        if notify_user:
            target_channels.append(conversation.user_id)
        if notify_staff:
            target_channels.append("staff")

        # 数据通道，这个realtime数据内容是什么
        data_channel = {
            "conversation_mode" : conversation.mode,
            "role" : message.role,
            "content" : message.content
        }


        # 插入数据，如果存在多个target，则需要多次插入
        for channel in target_channels:
            self._session.add(target=channel,data=data_channel)
