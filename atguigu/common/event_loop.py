"""
Windows的默认事件循环ProactorEventLoop和Psycopg不兼容，需要换成SelectorEventLoop
"""
import asyncio
import selectors
from typing import Coroutine


def run_async(coro:Coroutine):
    asyncio.run(coro,loop_factory=lambda:asyncio.SelectorEventLoop(selectors.SelectSelector()))