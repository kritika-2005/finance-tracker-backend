from pydantic import BaseModel, validator
from datetime import datetime
from typing import Optional
from .models import Role

class UserBase(BaseModel):
    username: str
    email: str

class UserCreate(UserBase):
    password: str
    role: Optional[Role] = Role.viewer

class User(UserBase):
    id: int
    role: Role

    class Config:
        from_attributes = True

class TransactionBase(BaseModel):
    amount: float
    type: str
    category: str
    date: datetime
    notes: Optional[str] = None

class TransactionCreate(TransactionBase):
    @validator('amount')
    def amount_must_be_positive(cls, v):
        if v <= 0:
            raise ValueError('Amount must be positive')
        return v

    @validator('type')
    def type_must_be_valid(cls, v):
        if v not in ["income", "expense"]:
            raise ValueError('Type must be income or expense')
        return v

class Transaction(TransactionBase):
    id: int
    user_id: int

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None