from typing import Optional, List
from pydantic import BaseModel, Field, EmailStr
from bson import ObjectId
import time

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)

class User(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    email: EmailStr
    full_name: Optional[str] = ''
    role: str = "customer"
    class Config:
        allow_population_by_field_name = True
        json_encoders = {ObjectId: str}

class Ticket(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    title: str
    description: str
    created_by: PyObjectId
    assigned_to: Optional[PyObjectId] = None
    status: str = "open"
    priority: str = "medium"
    tags: List[str] = []
    created_at: float = time.time()
    updated_at: float = time.time()
    attachments: List[str] = []
    class Config:
        allow_population_by_field_name = True
        json_encoders = {ObjectId: str}

class Comment(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    ticket_id: PyObjectId
    author: PyObjectId
    text: str
    created_at: float = time.time()
    class Config:
        allow_population_by_field_name = True
        json_encoders = {ObjectId: str}



# --- Enterprise models ---
from typing import Any, Dict
import time

class Agent(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    user_id: PyObjectId
    skills: List[str] = []
    is_online: bool = False
    workload: int = 0
    last_seen: float = time.time()

    class Config:
        allow_population_by_field_name = True
        json_encoders = {ObjectId: str}

class Team(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    name: str
    members: List[PyObjectId] = []
    lead: Optional[PyObjectId] = None

    class Config:
        allow_population_by_field_name = True
        json_encoders = {ObjectId: str}

class SLA(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    name: str
    first_response_seconds: int = 900
    resolution_seconds: int = 14400
    applicable_priorities: List[str] = []

    class Config:
        allow_population_by_field_name = True
        json_encoders = {ObjectId: str}

class WorkflowRule(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    name: str
    trigger: str  # e.g., ticket_created, comment_added, status_changed
    conditions: Dict[str, Any] = {}
    actions: List[Dict[str, Any]] = []  # e.g., [{'type':'assign','agent_id':'...'}, {'type':'notify','channel':'slack'}]
    enabled: bool = True

    class Config:
        allow_population_by_field_name = True
        json_encoders = {ObjectId: str}

class KnowledgeArticle(BaseModel):
    id: PyObjectId = Field(default_factory=PyObjectId, alias="_id")
    title: str
    content: str
    tags: List[str] = []
    created_by: Optional[PyObjectId] = None
    created_at: float = time.time()

    class Config:
        allow_population_by_field_name = True
        json_encoders = {ObjectId: str}
