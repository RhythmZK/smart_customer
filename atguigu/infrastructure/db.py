import logging

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from atguigu.common.event_loop import run_async
from atguigu.common.settings import get_settings
from atguigu.models.models import Base

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

# 构造引擎
engine = create_async_engine(url=get_settings().database_url, echo=False)
# 构造数据库工厂
session_factory = async_sessionmaker(engine, expire_on_commit=False)


# 从工厂中拿session实例

async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    async with session_factory() as session:
        yield session


async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
        logger.info("customer-service服务表结构初始化成功")


if __name__ == '__main__':
    run_async(init_db())
