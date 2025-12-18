from enum import Enum
from pydantic import BaseModel, Field
from typing import List
from position import Position


class Direction(Enum):
    RIGHT = "RIGHT"
    DOWN = "DOWN"


direction_offsets = {
    Direction.RIGHT: (0, 1),
    Direction.DOWN: (1, 0)
}


class Ship(BaseModel):
    position: Position
    direction: Direction


class Layout(BaseModel):
    four_deck: List[Ship] = Field(..., min_items=1, max_items=1)
    three_deck: List[Ship] = Field(..., min_items=2, max_items=2)
    two_deck: List[Ship] = Field(..., min_items=3, max_items=3)
    single_deck: List[Ship] = Field(..., min_items=4, max_items=4)
