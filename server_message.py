from enum import Enum
from pydantic import BaseModel, Field
from typing import Optional, Dict, Type
import json
from position import Position
from layout import Layout
from board import ShotResult


class GameResult(Enum):
    WIN = "WIN"
    LOOSE = "LOOSE"


class ServerMessageType(Enum):
    LAYOUT_REQUEST = "LAYOUT_REQUEST"
    TURN_REQUEST = "TURN_REQUEST"
    GAME_OVER = "GAME_OVER"


class ServerMessage(BaseModel):
    _registry: Dict[str, Type["ServerMessage"]] = {}

    @classmethod
    def parse_message(cls, data):
        return cls._registry[data.get("type")](**data)

    @classmethod
    def parse_raw(cls, raw, **kwargs):
        return cls.parse_message(json.loads(raw))

    type: ServerMessageType


class LayoutRequest(ServerMessage):
    type: ServerMessageType = Field(default=ServerMessageType.LAYOUT_REQUEST, Literal=True)
    address: str
    port: int


class TurnRequest(ServerMessage):
    type: ServerMessageType = Field(default=ServerMessageType.TURN_REQUEST, Literal=True)
    last_shot_result: Optional[ShotResult]
    opponent_move: Optional[Position]


class GameOver(ServerMessage):
    type: ServerMessageType = Field(default=ServerMessageType.GAME_OVER, Literal=True)
    game_result: GameResult
    opponent_layout: Optional[Layout]
    last_shot_result: Optional[ShotResult]
    opponent_move: Optional[Position]


ServerMessage._registry = {
    ServerMessageType.LAYOUT_REQUEST.value: LayoutRequest,
    ServerMessageType.TURN_REQUEST.value: TurnRequest,
    ServerMessageType.GAME_OVER.value: GameOver,
}
