import asyncio
import logging
from typing import Any

import httpx
from jedi.inference.compiled import access
from sqlalchemy import select

from atguigu.app.services.auth import encode_access_token
from atguigu.app.services.chat import ChatService
from atguigu.common.settings import get_settings, Settings
from atguigu.common.utils import get_utcnow
from atguigu.infrastructure.db import session_factory
from atguigu.models.models import ConversationTurn

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)





class AIWorker:

    async def start(self):
        logger.info("AIWorker已启动")

        while True:
            # 轮询获取轮次信息
            claimed_turn = self._claim_process_turn()
            # 如果没有，等待100ms后再进行查询
            await asyncio.sleep(get_settings().ai_worker_poll_interval_ms/1000)

    async def _claim_process_turn(self) -> bool:
        """
        领取轮次并且处理领取到的轮次
        :return:
        """
        async with session_factory() as session:
            char_service = ChatService(session)
            # 拿到处理后的payload
            mixed_return = char_service.claim_turn_build_payload()

            # 如果当前没有需要处理的到期轮次，直接返回，会在休眠后重新轮询
            if mixed_return is None:
                return False

            # 如果拿到了，解包
            claimed_turn, payload, user_id = mixed_return

            # 去调AI-Service
            ai_result,error = self._call_ai_service(payload,user_id)

            result = await char_service.finish_turn(claimed_turn,)



    async def _call_ai_service(self,payload,user_id) -> tuple[dict[str,Any] | None ,Exception | None]:

        access_token = encode_access_token(user_id)

        headers = {
            "Authorization": f"Bearer {access_token}",
            "X-Internal-Service-Token": get_settings().internal_service_token,
        }
        timeout = httpx.Timeout(get_settings().ai_timeout_seconds, connect=get_settings().ai_worker_max_attempts)

        try:
            async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
                response = await client.post(
                    f"{get_settings().ai_service_url}/internal/v1/agent/runs",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                return response.json(), None
        except Exception as exc:
            logger.exception("会话 %s 调用 AI Service 失败: %s", payload["conversation_id"], exc)
            return None, exc