"""
异步操作数据库
"""
import asyncio

from sqlalchemy import String, select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from atguigu.common.event_loop import run_async
from atguigu.common.settings import get_settings

settings = get_settings()
# 创建异步引擎
engine = create_async_engine(url=settings.database_url, echo=False)

# 创建异步工厂
AsyncSessionFactory = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True,autoincrement=True,)
    name: Mapped[str] = mapped_column(String(30))

    def __repr__(self) -> str:
        return f"id={self.id} name={self.name}"

async def demo():
    async with AsyncSessionFactory() as session:
        print("1.新增")
        user = User(name="zs")
        session.add(user)
        await session.commit()

        print("2.查询")
        stmt = select(User)
        select_result = (await session.scalars(stmt)).all()
        print(select_result)



async def main():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    await demo()

    await engine.dispose()

if __name__ == '__main__':
    run_async(main())
