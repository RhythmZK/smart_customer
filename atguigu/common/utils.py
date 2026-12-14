"""
@Author:蒋zk
@Time:2026/12/11
@Desc:
"""
import uuid
from datetime import datetime, UTC


def get_uid(prefix:str)->str:
    """
    生成随机uid
    :param prefix:uid前缀
    :return:
    """
    return f"{prefix}_{uuid.uuid4().hex}"

def get_utcnow():
    """
    获取当前时间
    :return:
    """
    return datetime.now(tz=UTC)