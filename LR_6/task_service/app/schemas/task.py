from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field

class Priority(str, Enum):
    low="low"; medium="medium"; high="high"; critical="critical"

class Status(str, Enum):
    new="new"; in_progress="in_progress"; on_review="on_review"; done="done"; rejected="rejected"

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    from_department: str
    to_department: str
    assignee: str | None = None
    author: str
    priority: Priority = Priority.medium
    deadline: datetime | None = None

class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    assignee: str | None = None
    priority: Priority | None = None
    deadline: datetime | None = None

class StatusChange(BaseModel):
    status: Status
    actor: str
    comment: str | None = None

class CommentCreate(BaseModel):
    author: str
    text: str = Field(min_length=1, max_length=3000)
