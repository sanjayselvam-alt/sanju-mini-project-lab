from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RegisterIn(BaseModel):
    organization_name: str = Field(min_length=2, max_length=160)
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    organization_id: UUID | None = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    organization_id: UUID


class MeOut(BaseModel):
    id: UUID
    email: EmailStr
    full_name: str
    organization_id: UUID
    organization_name: str
    role: str


class MemberIn(BaseModel):
    email: EmailStr
    role: Literal["manager", "sales", "viewer"] = "sales"


class MemberRoleUpdate(BaseModel):
    role: Literal["admin", "manager", "sales", "viewer"]


class MemberOut(BaseModel):
    user_id: UUID
    email: EmailStr
    full_name: str
    role: str
    joined_at: datetime | None = None


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    domain: str | None = Field(default=None, max_length=180)
    industry: str | None = Field(default=None, max_length=120)
    website: HttpUrl | None = None
    phone: str | None = Field(default=None, max_length=40)


class CompanyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=180)
    domain: str | None = Field(default=None, max_length=180)
    industry: str | None = Field(default=None, max_length=120)
    website: HttpUrl | None = None
    phone: str | None = Field(default=None, max_length=40)


class CompanyOut(ORMModel):
    id: UUID
    name: str
    domain: str | None
    industry: str | None
    website: str | None
    phone: str | None
    archived_at: datetime | None = None
    created_at: datetime


class ContactCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    job_title: str | None = Field(default=None, max_length=120)
    company_id: UUID | None = None
    status: Literal["New", "Qualified", "Customer", "Disqualified"] = "New"
    lead_source: str | None = Field(default=None, max_length=80)


class ContactUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    job_title: str | None = Field(default=None, max_length=120)
    company_id: UUID | None = None
    status: Literal["New", "Qualified", "Customer", "Disqualified"] | None = None
    lead_source: str | None = Field(default=None, max_length=80)


class ContactOut(ORMModel):
    id: UUID
    company_id: UUID | None
    name: str
    email: str | None
    phone: str | None
    job_title: str | None
    status: str
    lead_source: str | None
    lead_score: int
    score_reasons: list[str]
    archived_at: datetime | None = None
    created_at: datetime


class DealCreate(BaseModel):
    name: str = Field(min_length=1, max_length=180)
    company_id: UUID | None = None
    contact_id: UUID | None = None
    amount: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=2)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    stage: Literal["New", "Qualified", "Proposal", "Won", "Lost"] = "New"
    probability: int | None = Field(default=None, ge=0, le=100)
    expected_close_date: date | None = None


class DealUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=180)
    company_id: UUID | None = None
    contact_id: UUID | None = None
    amount: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    stage: Literal["New", "Qualified", "Proposal", "Won", "Lost"] | None = None
    probability: int | None = Field(default=None, ge=0, le=100)
    expected_close_date: date | None = None


class DealOut(ORMModel):
    id: UUID
    name: str
    company_id: UUID | None
    contact_id: UUID | None
    amount: Decimal
    currency: str
    stage: str
    probability: int
    expected_close_date: date | None
    archived_at: datetime | None = None
    created_at: datetime


class ActivityCreate(BaseModel):
    contact_id: UUID | None = None
    deal_id: UUID | None = None
    kind: Literal["note", "call", "meeting", "email", "status_change"] = "note"
    subject: str = Field(min_length=1, max_length=200)
    body: str | None = Field(default=None, max_length=10000)


class ActivityOut(ORMModel):
    id: UUID
    contact_id: UUID | None
    deal_id: UUID | None
    actor_user_id: UUID | None
    kind: str
    subject: str
    body: str | None
    occurred_at: datetime


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    contact_id: UUID | None = None
    deal_id: UUID | None = None
    assigned_user_id: UUID | None = None
    due_at: datetime | None = None


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    contact_id: UUID | None = None
    deal_id: UUID | None = None
    assigned_user_id: UUID | None = None
    due_at: datetime | None = None
    completed: bool | None = None


class TaskOut(ORMModel):
    id: UUID
    title: str
    contact_id: UUID | None
    deal_id: UUID | None
    assigned_user_id: UUID | None
    due_at: datetime | None
    completed_at: datetime | None
    archived_at: datetime | None = None
    created_at: datetime


class AuditEventOut(ORMModel):
    id: UUID
    actor_user_id: UUID | None
    action: str
    entity_type: str
    entity_id: str
    details: dict
    created_at: datetime


class ForecastMonth(BaseModel):
    month: str
    open_amount: Decimal
    weighted_amount: Decimal
    deal_count: int


class ForecastOut(BaseModel):
    currency: str
    open_pipeline: Decimal
    weighted_pipeline: Decimal
    won_revenue: Decimal
    months: list[ForecastMonth]
    methodology: str


class FinancialSummaryOut(BaseModel):
    currency: str
    won_revenue: Decimal
    open_pipeline: Decimal
    weighted_forecast: Decimal
    open_deals: int
    won_deals: int
    methodology: str
