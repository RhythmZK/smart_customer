"""
uvicorn web服务的启动入口

1. 定义FastAPI
2. 定义路由
3. 启动web服务

"""
import uvicorn

from atguigu.common.event_loop import run_async
from atguigu.common.settings import get_settings

async def uvicorn_run_async():
    server = uvicorn.Server(config=uvicorn.Config(
        app="atguigu.app.app:app",
        host=get_settings().api_host,
        port=get_settings().api_port,
        loop = "none"
    ))

    await server.serve()

if __name__ == "__main__":
    run_async(uvicorn_run_async())