from datetime import datetime
from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str

class UserResponse(BaseModel):
    id: int
    username: str
    created_at: datetime

    class Config:
        from_attributes = True

class MessageResponse(BaseModel):
    id: int
    sender_id: int
    username: str
    content: str
    is_file: bool
    created_at: datetime

    class Config:
        from_attributes = True
