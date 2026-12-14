"""
@Author:蒋zk
@Time:2026/12/11
@Desc:
"""
from enum import StrEnum


class MessageRole(StrEnum):
    AI="AI"
    HUMAN="HUMAN"
    USER="USER"

class ConversationMode(StrEnum):
    AI = "AI"
    QUEUED = "QUEUED"
    HUMAN = "HUMAN"
    CLOSED = "CLOSED"

class TurnStatus(StrEnum):
    COLLECTING = "COLLECTING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    SUPERSEDED = "SUPERSEDED"
    FAILED = "FAILED"

class HandoffStatus(StrEnum):
    WAITING = "WAITING"
    ACTIVE = "ACTIVE"
    RESOLVE = "RESOLVE"