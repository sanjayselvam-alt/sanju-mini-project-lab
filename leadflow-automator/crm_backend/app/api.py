import re
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.dependencies import CurrentContext, get_current_context, require_roles
from app.models import Activity, Company, Contact, Deal, Membership, Organization, Task, User
from app.schemas import (
    ActivityCreate, ActivityOut, CompanyCreate, CompanyOut, ContactCreate, ContactOut,
    CompanyUpdate, ContactUpdate, DealCreate, DealOut, DealUpdate, FinancialSummaryOut, ForecastOut, LoginIn, MeOut, MemberIn,
    MemberOut, RegisterIn, TaskCreate, TaskOut, TokenOut,
)
from app.security import DUMMY_PASSWORD_HASH, create_access_token, hash_password, verify_password
from app.services.forecast import STAGE_PROBABILITY, build_forecast
from app.services.scoring import score_lead

router = APIRouter()
WRITE_ROLES = ("admin", "manager", "sales")
ENGAGEMENT_KINDS = ("note", "call", "meeting", "email")


def _slug(value: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")[:120] or "workspace"
    return base + "-" + uuid4().hex[:8]


def _record_or_404(db: Session, model, record_id: UUID, organization_id: UUID):
    item = db.scalar(select(model).where(model.id == record_id, model.organization_id == organization_id))
    if item is None:
        raise HTTPException(status_code=404, detail="Record not found.")
    return item


def _validate_related(db: Session, model, record_id: UUID | None, organization_id: UUID, label: str):
    if record_id is None:
        return None
    item = db.scalar(select(model).where(model.id == record_id, model.organization_id == organization_id))
    if item is None:
        raise HTTPException(status_code=404, detail=label + " not found in this workspace.")
    return item


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A record with those unique details already exists.")


def _refresh_contact_score(db: Session, contact: Contact) -> None:
    company = _validate_related(db, Company, contact.company_id, contact.organization_id, "Company")
    recent_count = db.scalar(
        select(func.count(Activity.id)).where(
            Activity.organization_id == contact.organization_id,
            Activity.contact_id == contact.id,
            Activity.kind.in_(ENGAGEMENT_KINDS),
            Activity.occurred_at >= datetime.now(timezone.utc) - timedelta(days=30),
        )
    ) or 0
    result = score_lead(
        has_company=company is not None,
        industry=company.industry if company else None,
        lead_source=contact.lead_source,
        recent_activity_count=recent_count,
        status=contact.status,
    )
    contact.lead_score = result.score
    contact.score_reasons = result.reasons


@router.post("/auth/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterIn, db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    organization = Organization(name=payload.organization_name.strip(), slug=_slug(payload.organization_name))
    user = User(email=email, full_name=payload.full_name.strip(), password_hash=hash_password(payload.password))
    db.add_all([organization, user])
    db.flush()
    membership = Membership(organization_id=organization.id, user_id=user.id, role="admin")
    db.add(membership)
    _commit(db)
    token = create_access_token(user.id, organization.id, membership.role)
    return TokenOut(
        access_token=token,
        expires_in=settings.access_token_minutes * 60,
        organization_id=organization.id,
    )


@router.post("/auth/login", response_model=TokenOut)
def login(payload: LoginIn, db: Session = Depends(get_db)):
    email = str(payload.email).lower()
    user = db.scalar(select(User).where(User.email == email))
    stored_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    valid = verify_password(payload.password, stored_hash)
    if not user or not valid or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    memberships = list(
        db.scalars(select(Membership).where(Membership.user_id == user.id).order_by(Membership.created_at))
    )
    if payload.organization_id:
        membership = next((m for m in memberships if m.organization_id == payload.organization_id), None)
    else:
        membership = memberships[0] if memberships else None
    if membership is None:
        raise HTTPException(status_code=403, detail="No access to the selected workspace.")
    token = create_access_token(user.id, membership.organization_id, membership.role)
    return TokenOut(
        access_token=token,
        expires_in=settings.access_token_minutes * 60,
        organization_id=membership.organization_id,
    )


@router.get("/auth/me", response_model=MeOut)
def me(context: CurrentContext = Depends(get_current_context)):
    return MeOut(
        id=context.user.id,
        email=context.user.email,
        full_name=context.user.full_name,
        organization_id=context.organization.id,
        organization_name=context.organization.name,
        role=context.membership.role,
    )


@router.get("/team/members", response_model=list[MemberOut])
def list_members(
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(User, Membership.role)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.organization_id == context.organization.id)
        .order_by(User.full_name)
    ).all()
    return [
        MemberOut(user_id=user.id, email=user.email, full_name=user.full_name, role=role)
        for user, role in rows
    ]


@router.post("/team/members", response_model=MemberOut, status_code=201)
def add_existing_member(
    payload: MemberIn,
    context: CurrentContext = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(User).where(User.email == str(payload.email).lower(), User.is_active.is_(True))
    )
    if not user:
        raise HTTPException(status_code=404, detail="Create the user's account before adding them to this workspace.")
    if db.scalar(select(Membership.id).where(
        Membership.user_id == user.id,
        Membership.organization_id == context.organization.id,
    )):
        raise HTTPException(status_code=409, detail="User is already a workspace member.")
    membership = Membership(
        organization_id=context.organization.id,
        user_id=user.id,
        role=payload.role,
    )
    db.add(membership)
    _commit(db)
    return MemberOut(user_id=user.id, email=user.email, full_name=user.full_name, role=membership.role)


@router.get("/companies", response_model=list[CompanyOut])
def list_companies(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    return list(db.scalars(
        select(Company)
        .where(Company.organization_id == context.organization.id)
        .order_by(Company.name).offset(offset).limit(limit)
    ))


@router.post("/companies", response_model=CompanyOut, status_code=201)
def create_company(
    payload: CompanyCreate,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    company = Company(
        organization_id=context.organization.id,
        name=payload.name.strip(),
        domain=payload.domain,
        industry=payload.industry,
        website=str(payload.website) if payload.website else None,
        phone=payload.phone,
    )
    db.add(company)
    _commit(db)
    return company



@router.patch("/companies/{company_id}", response_model=CompanyOut)
def update_company(
    company_id: UUID,
    payload: CompanyUpdate,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    company = _record_or_404(db, Company, company_id, context.organization.id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(company, field, str(value) if field == "website" and value else value)
    _commit(db)
    return company


@router.get("/contacts", response_model=list[ContactOut])
def list_contacts(
    q: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    stmt = select(Contact).where(Contact.organization_id == context.organization.id)
    if status_filter:
        stmt = stmt.where(Contact.status == status_filter)
    if q:
        search = "%" + q.strip().replace("%", r"\%").replace("_", r"\_") + "%"
        stmt = stmt.where(Contact.name.ilike(search) | Contact.email.ilike(search))
    return list(db.scalars(stmt.order_by(Contact.created_at.desc()).offset(offset).limit(limit)))


@router.post("/contacts", response_model=ContactOut, status_code=201)
def create_contact(
    payload: ContactCreate,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    company = _validate_related(db, Company, payload.company_id, context.organization.id, "Company")
    result = score_lead(
        has_company=company is not None,
        industry=company.industry if company else None,
        lead_source=payload.lead_source,
        recent_activity_count=0,
        status=payload.status,
    )
    contact = Contact(
        organization_id=context.organization.id,
        company_id=payload.company_id,
        name=payload.name.strip(),
        email=str(payload.email).lower() if payload.email else None,
        phone=payload.phone,
        job_title=payload.job_title,
        status=payload.status,
        lead_source=payload.lead_source,
        lead_score=result.score,
        score_reasons=result.reasons,
    )
    db.add(contact)
    db.flush()
    db.add(Activity(
        organization_id=context.organization.id,
        contact_id=contact.id,
        actor_user_id=context.user.id,
        kind="status_change",
        subject="Contact created",
        body="Initial contact record created.",
    ))
    _commit(db)
    return contact



@router.patch("/contacts/{contact_id}", response_model=ContactOut)
def update_contact(
    contact_id: UUID,
    payload: ContactUpdate,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    contact = _record_or_404(db, Contact, contact_id, context.organization.id)
    old_status = contact.status
    values = payload.model_dump(exclude_unset=True)
    if "company_id" in values:
        _validate_related(db, Company, values["company_id"], context.organization.id, "Company")
    for field, value in values.items():
        if field == "email":
            value = str(value).lower() if value else None
        setattr(contact, field, value)
    if old_status != contact.status:
        db.add(Activity(
            organization_id=context.organization.id,
            contact_id=contact.id,
            actor_user_id=context.user.id,
            kind="status_change",
            subject="Contact status changed",
            body=old_status + " -> " + contact.status,
        ))
    _refresh_contact_score(db, contact)
    _commit(db)
    return contact


@router.get("/contacts/{contact_id}/timeline", response_model=list[ActivityOut])
def contact_timeline(
    contact_id: UUID,
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    _record_or_404(db, Contact, contact_id, context.organization.id)
    return list(db.scalars(
        select(Activity)
        .where(Activity.organization_id == context.organization.id, Activity.contact_id == contact_id)
        .order_by(Activity.occurred_at.desc()).limit(200)
    ))


@router.post("/activities", response_model=ActivityOut, status_code=201)
def create_activity(
    payload: ActivityCreate,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    _validate_related(db, Contact, payload.contact_id, context.organization.id, "Contact")
    _validate_related(db, Deal, payload.deal_id, context.organization.id, "Deal")
    if payload.contact_id is None and payload.deal_id is None:
        raise HTTPException(status_code=422, detail="An activity must be linked to a contact or deal.")
    activity = Activity(
        organization_id=context.organization.id,
        actor_user_id=context.user.id,
        contact_id=payload.contact_id,
        deal_id=payload.deal_id,
        kind=payload.kind,
        subject=payload.subject.strip(),
        body=payload.body,
    )
    db.add(activity)
    db.flush()
    if payload.contact_id is not None:
        contact = _record_or_404(db, Contact, payload.contact_id, context.organization.id)
        _refresh_contact_score(db, contact)
    _commit(db)
    return activity


@router.get("/deals", response_model=list[DealOut])
def list_deals(
    stage: str | None = None,
    limit: int = Query(100, ge=1, le=300),
    offset: int = Query(0, ge=0),
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    stmt = select(Deal).where(Deal.organization_id == context.organization.id)
    if stage:
        stmt = stmt.where(Deal.stage == stage)
    return list(db.scalars(stmt.order_by(Deal.created_at.desc()).offset(offset).limit(limit)))


@router.post("/deals", response_model=DealOut, status_code=201)
def create_deal(
    payload: DealCreate,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    _validate_related(db, Company, payload.company_id, context.organization.id, "Company")
    _validate_related(db, Contact, payload.contact_id, context.organization.id, "Contact")
    chosen_currency = payload.currency.upper()
    existing_currency = db.scalar(
        select(Deal.currency).where(Deal.organization_id == context.organization.id).limit(1)
    )
    if existing_currency and existing_currency != chosen_currency:
        raise HTTPException(status_code=409, detail="This workspace has one reporting currency. Convert the amount before creating a deal.")
    probability = payload.probability if payload.probability is not None else STAGE_PROBABILITY[payload.stage]
    deal = Deal(
        organization_id=context.organization.id,
        company_id=payload.company_id,
        contact_id=payload.contact_id,
        name=payload.name.strip(),
        amount=payload.amount,
        currency=chosen_currency,
        stage=payload.stage,
        probability=probability,
        expected_close_date=payload.expected_close_date,
    )
    db.add(deal)
    db.flush()
    db.add(Activity(
        organization_id=context.organization.id,
        contact_id=payload.contact_id,
        deal_id=deal.id,
        actor_user_id=context.user.id,
        kind="status_change",
        subject="Deal created",
        body="Stage: " + payload.stage,
    ))
    _commit(db)
    return deal



@router.patch("/deals/{deal_id}", response_model=DealOut)
def update_deal(
    deal_id: UUID,
    payload: DealUpdate,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    deal = _record_or_404(db, Deal, deal_id, context.organization.id)
    previous_stage = deal.stage
    values = payload.model_dump(exclude_unset=True)
    for field, value in values.items():
        if field != "probability":
            setattr(deal, field, value)
    if "probability" in values:
        deal.probability = values["probability"] if values["probability"] is not None else STAGE_PROBABILITY[deal.stage]
    elif "stage" in values:
        deal.probability = STAGE_PROBABILITY[deal.stage]
    if previous_stage != deal.stage:
        db.add(Activity(
            organization_id=context.organization.id,
            contact_id=deal.contact_id,
            deal_id=deal.id,
            actor_user_id=context.user.id,
            kind="status_change",
            subject="Deal stage changed",
            body=previous_stage + " -> " + deal.stage,
        ))
    _commit(db)
    return deal


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    include_completed: bool = False,
    limit: int = Query(100, ge=1, le=300),
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    stmt = select(Task).where(Task.organization_id == context.organization.id)
    if not include_completed:
        stmt = stmt.where(Task.completed_at.is_(None))
    return list(db.scalars(stmt.order_by(Task.due_at.asc().nullslast()).limit(limit)))


@router.post("/tasks", response_model=TaskOut, status_code=201)
def create_task(
    payload: TaskCreate,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    _validate_related(db, Contact, payload.contact_id, context.organization.id, "Contact")
    _validate_related(db, Deal, payload.deal_id, context.organization.id, "Deal")
    assigned_user_id = payload.assigned_user_id or context.user.id
    membership = db.scalar(select(Membership.id).where(
        Membership.organization_id == context.organization.id,
        Membership.user_id == assigned_user_id,
    ))
    if not membership:
        raise HTTPException(status_code=422, detail="Assignee must be a member of this workspace.")
    task = Task(
        organization_id=context.organization.id,
        assigned_user_id=assigned_user_id,
        contact_id=payload.contact_id,
        deal_id=payload.deal_id,
        title=payload.title.strip(),
        due_at=payload.due_at,
    )
    db.add(task)
    _commit(db)
    return task


@router.patch("/tasks/{task_id}/complete", response_model=TaskOut)
def complete_task(
    task_id: UUID,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    task = _record_or_404(db, Task, task_id, context.organization.id)
    task.completed_at = task.completed_at or datetime.now(timezone.utc)
    _commit(db)
    return task


@router.get("/analytics/forecast", response_model=ForecastOut)
def sales_forecast(
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    deals = list(db.scalars(select(Deal).where(Deal.organization_id == context.organization.id)))
    return build_forecast(deals)


@router.get("/analytics/financial", response_model=FinancialSummaryOut)
def financial_summary(
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    deals = list(db.scalars(select(Deal).where(Deal.organization_id == context.organization.id)))
    report = build_forecast(deals)
    open_deals = sum(1 for deal in deals if deal.stage not in {"Won", "Lost"})
    won_deals = sum(1 for deal in deals if deal.stage == "Won")
    return FinancialSummaryOut(
        currency=report["currency"],
        won_revenue=report["won_revenue"],
        open_pipeline=report["open_pipeline"],
        weighted_forecast=report["weighted_pipeline"],
        open_deals=open_deals,
        won_deals=won_deals,
        methodology=report["methodology"] + " Values are based only on this CRM workspace's deal records.",
    )


@router.get("/analytics/lead-scoring")
def lead_scoring_overview(
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    contacts = list(db.scalars(
        select(Contact)
        .where(Contact.organization_id == context.organization.id)
        .order_by(Contact.lead_score.desc(), Contact.created_at.desc())
        .limit(100)
    ))
    return {
        "items": [
            {"contact_id": str(contact.id), "name": contact.name, "score": contact.lead_score, "reasons": contact.score_reasons}
            for contact in contacts
        ],
        "methodology": "Explainable rules using company profile, recorded lead source, recent CRM engagement and sales qualification status. No sensitive personal or financial attributes are used.",
    }
