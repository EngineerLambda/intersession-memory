from pydantic import BaseModel
import datetime
# from bson.objectid import ObjectId


class User(BaseModel):
    id: str
    name: str
    email: str

class Message(BaseModel):
    id: str
    content: str
    kind: str
    created_at: datetime.datetime
    updated_at: datetime.datetime = datetime.datetime.now()

class Session(BaseModel):
    user: User
    session_id: str
    session_name: str
    created_at: datetime.datetime = datetime.datetime.now()
    last_updated: datetime.datetime = datetime.datetime.now() 
    messages: list[Message] = []

class MessageRequest(BaseModel):
    content: str
    kind: str

class MessageResponse(BaseModel):
    id: str
    content: str
    sender: User
    created_at: datetime.datetime
    updated_at: datetime.datetime = datetime.datetime.now()
