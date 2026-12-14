"""
@Author:蒋zk
@Time:2026/12/10
@Desc:
"""
import jwt
from fastapi import HTTPException,status

from atguigu.app.schemas import CurrentUser
from atguigu.common.settings import get_settings


def authorize_user(authorization:str|None,*inner_role)->CurrentUser:
    if authorization is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,detail="无认证信息，禁止访问")

    # 提取加密后的认证信息、
    ## 先去掉开头的Bearer
    authorization = authorization.split(" ",1)[1]

    ## 对加密信息进行解密
    current_user = decode_access_token(authorization)

    if current_user.role not in inner_role:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="当前用户无访问权限")

    return current_user


def decode_access_token(access_token:str)->CurrentUser:
    settings = get_settings()

    decoded_text = jwt.decode(jwt=access_token,key=settings.jwt_secret,algorithms=[settings.jwt_algorithm],)

    return CurrentUser.model_validate(decoded_text)

def encode_access_token(user_id:str)->str:
    settings = get_settings()

    encoded_text = jwt.encode(payload=CurrentUser(user_id=user_id).model_dump(),key=settings.jwt_secret,algorithm=settings.jwt_algorithm)

    return encoded_text
