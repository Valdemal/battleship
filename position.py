from pydantic import BaseModel


class Position(BaseModel):
    column: str
    row: int
