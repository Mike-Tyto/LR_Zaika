from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class UserRegisteredPayload(BaseModel):
    user_id: str
    login: str = Field(min_length=3, max_length=32)
    role: Literal["client", "admin"]


class UserLoggedInPayload(BaseModel):
    user_id: str
    ts: datetime


class AccountOpenedPayload(BaseModel):
    account_id: str
    owner_id: str
    type: Literal["current", "savings"]
    currency: str = Field(min_length=3, max_length=3)


class AccountClosedPayload(BaseModel):
    account_id: str


class MoneyMovementPayload(BaseModel):
    operation_id: str
    account_id: str
    amount: float = Field(gt=0)
    currency: str | None = None
    ts: datetime

    @field_validator("amount")
    @classmethod
    def _positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("amount must be > 0")
        return v


class DepositRequestedPayload(BaseModel):
    account_id: str
    amount: float = Field(gt=0)
    currency: str


class WithdrawalRequestedPayload(BaseModel):
    account_id: str
    amount: float = Field(gt=0)


class TransferRequestedPayload(BaseModel):
    from_account: str
    to_account: str
    amount: float = Field(gt=0)
    currency: str


class TransferCompletedPayload(BaseModel):
    operation_id: str
    from_account: str
    to_account: str
    amount: float = Field(gt=0)
    fee: float = Field(ge=0)
    ts: datetime


class TransferRejectedPayload(BaseModel):
    from_account: str
    to_account: str
    amount: float
    reason: str


class FeeChargedPayload(BaseModel):
    operation_id: str
    account_id: str
    fee: float = Field(ge=0)


class FraudDetectedPayload(BaseModel):
    user_id: str
    operation: str
    reason: str


class OperationReversedPayload(BaseModel):
    operation_id: str
    reason: str