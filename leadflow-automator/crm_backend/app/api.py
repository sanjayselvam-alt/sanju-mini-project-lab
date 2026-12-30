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
from app.models import (
    Activity, AuditEvent, Company, Contact, Deal, Membership, Organization, Task, User,
)
from app.schemas import (
    ActivityCreate, ActivityOut, AuditEventOut, CompanyCreate, CompanyOut, CompanyUpdate,
    ContactCreate, ContactOut, ContactUpdate, DealCreate, DealOut, DealUpdate,
    FinancialSummaryOut, ForecastOut, LoginIn, MeOut, MemberIn, MemberOut,
    MemberRoleUpdate, RegisterIn, TaskCreate, TaskOut, TaskUpdate, TokenOut,
)
from app.security import DUMMY_PASSWORD_HASH, create_access_token, hash_password, verify_password
from app.services.forecast import STAGE_PROBABILITY, build_forecast
from app.services.scoring import score_lead

router = APIRouter()
WRITE_ROLES = ("admin", "manager", "sales")
ADMIN_ROLES = ("admin",)
ENGAGEMENT_KINDS = ("note", "call", "meeting", "email")


def _slug(value: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")[:120] or "workspace"
    return base + "-" + uuid4().hex[:8]


def _record_or_404(db: Session, model, record_id: UUID, organization_id: UUID):
    stmt = select(model).where(model.id == record_id, model.organization_id == organization_id)
    if hasattr(model, "archived_at"):
        stmt = stmt.where(model.archived_at.is_(None))
    item = db.scalar(stmt)
    if item is None:
        raise HTTPException(status_code=404, detail="Record not found.")
    return item


def _validate_related(db: Session, model, record_id: UUID | None, organization_id: UUID, label: str):
    if record_id is None:
        return None
    item = _record_or_404(db, model, record_id, organization_id)
    if item is None:
        raise HTTPException(status_code=404, detail=label + " not found in this workspace.")
    return item


def _audit(
    db: Session,
    context: CurrentContext,
    action: str,
    entity_type: str,
    entity_id: UUID | str,
    details: dict | None = None,
) -> None:
    db.add(AuditEvent(
        organization_id=context.organization.id,
        actor_user_id=context.user.id,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=details or {},
    ))


def _commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A record with those unique details already exists.")


def _refresh_contact_score(db: Session, contact: Contact) -> None:
    company = db.scalar(select(Company).where(
        Company.id == contact.company_id,
        Company.organization_id == contact.organization_id,
        Company.archived_at.is_(None),
    )) if contact.company_id else None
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


def _validate_assignee(db: Session, user_id: UUID | None, organization_id: UUID, fallback: UUID) -> UUID:
    chosen = user_id or fallback
    membership = db.scalar(select(Membership.id).where(
        Membership.organization_id == organization_id,
        Membership.user_id == chosen,
    ))
    if not membership:
        raise HTTPException(status_code=422, detail="Assignee must be a member of this workspace.")
    return chosen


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
        membership = next((item for item in memberships if item.organization_id == payload.organization_id), None)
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
        select(User, Membership.role, Membership.created_at)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.organization_id == context.organization.id, User.is_active.is_(True))
        .order_by(User.full_name)
    ).all()
    return [
        MemberOut(user_id=user.id, email=user.email, full_name=user.full_name, role=role, joined_at=joined_at)
        for user, role, joined_at in rows
    ]


@router.post("/team/members", response_model=MemberOut, status_code=201)
def add_existing_member(
    payload: MemberIn,
    context: CurrentContext = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.email == str(payload.email).lower(), User.is_active.is_(True)))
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
    db.flush()
    _audit(db, context, "member_added", "membership", membership.id, {"role": payload.role})
    _commit(db)
    return MemberOut(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=membership.role,
        joined_at=membership.created_at,
    )


@router.patch("/team/members/{user_id}", response_model=MemberOut)
def update_member_role(
    user_id: UUID,
    payload: MemberRoleUpdate,
    context: CurrentContext = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    membership = db.scalar(select(Membership).where(
        Membership.organization_id == context.organization.id,
        Membership.user_id == user_id,
    ))
    user = db.get(User, user_id)
    if membership is None or user is None or not user.is_active:
        raise HTTPException(status_code=404, detail="Workspace member not found.")
    if membership.role == "admin" and payload.role != "admin":
        admin_count = db.scalar(select(func.count(Membership.id)).where(
            Membership.organization_id == context.organization.id,
            Membership.role == "admin",
        )) or 0
        if admin_count <= 1:
            raise HTTPException(status_code=409, detail="The workspace must retain at least one admin.")
    old_role = membership.role
    membership.role = payload.role
    _audit(db, context, "member_role_changed", "membership", membership.id, {"from": old_role, "to": payload.role})
    _commit(db)
    return MemberOut(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=membership.role,
        joined_at=membership.created_at,
    )


@router.delete("/team/members/{user_id}", status_code=204)
def remove_member(
    user_id: UUID,
    context: CurrentContext = Depends(require_roles(*ADMIN_ROLES)),
    db: Session = Depends(get_db),
):
    membership = db.scalar(select(Membership).where(
        Membership.organization_id == context.organization.id,
        Membership.user_id == user_id,
    ))
    if membership is None:
        raise HTTPException(status_code=404, detail="Workspace member not found.")
    if membership.role == "admin":
        admin_count = db.scalar(select(func.count(Membership.id)).where(
            Membership.organization_id == context.organization.id,
            Membership.role == "admin",
        )) or 0
        if admin_count <= 1:
            raise HTTPException(status_code=409, detail="The workspace must retain at least one admin.")
    _audit(db, context, "member_removed", "membership", membership.id, {})
    db.delete(membership)
    _commit(db)
    return None


@router.get("/companies", response_model=list[CompanyOut])
def list_companies(
    q: str | None = None,
    include_archived: bool = False,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    stmt = select(Company).where(Company.organization_id == context.organization.id)
    if not include_archived:
        stmt = stmt.where(Company.archived_at.is_(None))
    if q:
        needle = "%" + q.strip().replace("%", r"\%").replace("_", r"\_") + "%"
        stmt = stmt.where(Company.name.ilike(needle) | Company.domain.ilike(needle))
    return list(db.scalars(stmt.order_by(Company.name).offset(offset).limit(limit)))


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
    db.flush()
    _audit(db, context, "created", "company", company.id, {})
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
    values = payload.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
    for field, value in values.items():
        setattr(company, field, str(value) if field == "website" and value else value)
    _audit(db, context, "updated", "company", company.id, {"fields": sorted(values)})
    _commit(db)
    return company


@router.delete("/companies/{company_id}", status_code=204)
def archive_company(
    company_id: UUID,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    company = _record_or_404(db, Company, company_id, context.organization.id)
    company.archived_at = datetime.now(timezone.utc)
    _audit(db, context, "archived", "company", company.id, {})
    _commit(db)
    return None


@router.get("/contacts", response_model=list[ContactOut])
def list_contacts(
    q: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    include_archived: bool = False,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    stmt = select(Contact).where(Contact.organization_id == context.organization.id)
    if not include_archived:
        stmt = stmt.where(Contact.archived_at.is_(None))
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
    _audit(db, context, "created", "contact", contact.id, {})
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
    if not values:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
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
    _audit(db, context, "updated", "contact", contact.id, {"fields": sorted(values)})
    _commit(db)
    return contact


@router.delete("/contacts/{contact_id}", status_code=204)
def archive_contact(
    contact_id: UUID,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    contact = _record_or_404(db, Contact, contact_id, context.organization.id)
    contact.archived_at = datetime.now(timezone.utc)
    _audit(db, context, "archived", "contact", contact.id, {})
    _commit(db)
    return None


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
        .order_by(Activity.occurred_at.desc())
        .limit(200)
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
    _audit(db, context, "created", "activity", activity.id, {"kind": payload.kind})
    _commit(db)
    return activity


@router.get("/deals", response_model=list[DealOut])
def list_deals(
    stage: str | None = None,
    q: str | None = None,
    include_archived: bool = False,
    limit: int = Query(100, ge=1, le=300),
    offset: int = Query(0, ge=0),
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    stmt = select(Deal).where(Deal.organization_id == context.organization.id)
    if not include_archived:
        stmt = stmt.where(Deal.archived_at.is_(None))
    if stage:
        stmt = stmt.where(Deal.stage == stage)
    if q:
        needle = "%" + q.strip().replace("%", r"\%").replace("_", r"\_") + "%"
        stmt = stmt.where(Deal.name.ilike(needle))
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
        select(Deal.currency).where(
            Deal.organization_id == context.organization.id,
            Deal.archived_at.is_(None),
        ).limit(1)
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
    _audit(db, context, "created", "deal", deal.id, {"stage": payload.stage})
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
    if "company_id" in values:
        _validate_related(db, Company, values["company_id"], context.organization.id, "Company")
    if "contact_id" in values:
        _validate_related(db, Contact, values["contact_id"], context.organization.id, "Contact")
    if not values:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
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
    _audit(db, context, "updated", "deal", deal.id, {"fields": sorted(values)})
    _commit(db)
    return deal


@router.delete("/deals/{deal_id}", status_code=204)
def archive_deal(
    deal_id: UUID,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    deal = _record_or_404(db, Deal, deal_id, context.organization.id)
    deal.archived_at = datetime.now(timezone.utc)
    _audit(db, context, "archived", "deal", deal.id, {})
    _commit(db)
    return None


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    include_completed: bool = False,
    include_archived: bool = False,
    assigned_to_me: bool = False,
    limit: int = Query(100, ge=1, le=300),
    offset: int = Query(0, ge=0),
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    stmt = select(Task).where(Task.organization_id == context.organization.id)
    if not include_archived:
        stmt = stmt.where(Task.archived_at.is_(None))
    if not include_completed:
        stmt = stmt.where(Task.completed_at.is_(None))
    if assigned_to_me:
        stmt = stmt.where(Task.assigned_user_id == context.user.id)
    return list(db.scalars(stmt.order_by(Task.due_at.asc().nullslast()).offset(offset).limit(limit)))


@router.post("/tasks", response_model=TaskOut, status_code=201)
def create_task(
    payload: TaskCreate,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    _validate_related(db, Contact, payload.contact_id, context.organization.id, "Contact")
    _validate_related(db, Deal, payload.deal_id, context.organization.id, "Deal")
    assigned_user_id = _validate_assignee(db, payload.assigned_user_id, context.organization.id, context.user.id)
    task = Task(
        organization_id=context.organization.id,
        assigned_user_id=assigned_user_id,
        contact_id=payload.contact_id,
        deal_id=payload.deal_id,
        title=payload.title.strip(),
        due_at=payload.due_at,
    )
    db.add(task)
    db.flush()
    _audit(db, context, "created", "task", task.id, {"assigned_user_id": str(assigned_user_id)})
    _commit(db)
    return task


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def update_task(
    task_id: UUID,
    payload: TaskUpdate,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    task = _record_or_404(db, Task, task_id, context.organization.id)
    values = payload.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(status_code=422, detail="Provide at least one field to update.")
    if "contact_id" in values:
        _validate_related(db, Contact, values["contact_id"], context.organization.id, "Contact")
    if "deal_id" in values:
        _validate_related(db, Deal, values["deal_id"], context.organization.id, "Deal")
    if "assigned_user_id" in values:
        values["assigned_user_id"] = _validate_assignee(
            db, values["assigned_user_id"], context.organization.id, context.user.id
        )
    completed = values.pop("completed", None) if "completed" in values else None
    for field, value in values.items():
        setattr(task, field, value)
    if completed is not None:
        task.completed_at = datetime.now(timezone.utc) if completed else None
    _audit(db, context, "updated", "task", task.id, {"fields": sorted(payload.model_fields_set)})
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
    _audit(db, context, "completed", "task", task.id, {})
    _commit(db)
    return task


@router.delete("/tasks/{task_id}", status_code=204)
def archive_task(
    task_id: UUID,
    context: CurrentContext = Depends(require_roles(*WRITE_ROLES)),
    db: Session = Depends(get_db),
):
    task = _record_or_404(db, Task, task_id, context.organization.id)
    task.archived_at = datetime.now(timezone.utc)
    _audit(db, context, "archived", "task", task.id, {})
    _commit(db)
    return None


@router.get("/audit/events", response_model=list[AuditEventOut])
def list_audit_events(
    limit: int = Query(100, ge=1, le=300),
    offset: int = Query(0, ge=0),
    context: CurrentContext = Depends(require_roles("admin", "manager")),
    db: Session = Depends(get_db),
):
    return list(db.scalars(
        select(AuditEvent)
        .where(AuditEvent.organization_id == context.organization.id)
        .order_by(AuditEvent.created_at.desc())
        .offset(offset)
        .limit(limit)
    ))


@router.get("/analytics/dashboard")
def dashboard_analytics(
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    org_id = context.organization.id
    now = datetime.now(timezone.utc)
    recent = now - timedelta(days=7)
    contacts = db.scalar(select(func.count(Contact.id)).where(
        Contact.organization_id == org_id, Contact.archived_at.is_(None)
    )) or 0
    companies = db.scalar(select(func.count(Company.id)).where(
        Company.organization_id == org_id, Company.archived_at.is_(None)
    )) or 0
    active_deals = list(db.scalars(select(Deal).where(
        Deal.organization_id == org_id, Deal.archived_at.is_(None)
    )))
    open_deals = [deal for deal in active_deals if deal.stage not in {"Won", "Lost"}]
    overdue_tasks = db.scalar(select(func.count(Task.id)).where(
        Task.organization_id == org_id,
        Task.archived_at.is_(None),
        Task.completed_at.is_(None),
        Task.due_at < now,
    )) or 0
    recent_activities = db.scalar(select(func.count(Activity.id)).where(
        Activity.organization_id == org_id,
        Activity.occurred_at >= recent,
    )) or 0
    forecast = build_forecast(active_deals)
    stage_counts = {
        stage: sum(1 for deal in active_deals if deal.stage == stage)
        for stage in ("New", "Qualified", "Proposal", "Won", "Lost")
    }
    return {
        "contacts": contacts,
        "companies": companies,
        "open_deals": len(open_deals),
        "open_pipeline": forecast["open_pipeline"],
        "weighted_forecast": forecast["weighted_pipeline"],
        "won_revenue": forecast["won_revenue"],
        "overdue_tasks": overdue_tasks,
        "activities_last_7_days": recent_activities,
        "deal_stages": stage_counts,
        "currency": forecast["currency"],
    }


@router.get("/analytics/forecast", response_model=ForecastOut)
def sales_forecast(
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    deals = list(db.scalars(select(Deal).where(
        Deal.organization_id == context.organization.id,
        Deal.archived_at.is_(None),
    )))
    return build_forecast(deals)


@router.get("/analytics/financial", response_model=FinancialSummaryOut)
def financial_summary(
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    deals = list(db.scalars(select(Deal).where(
        Deal.organization_id == context.organization.id,
        Deal.archived_at.is_(None),
    )))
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
        methodology=report["methodology"] + " Values are based only on this CRM workspace's active deal records.",
    )


@router.get("/analytics/lead-scoring")
def lead_scoring_overview(
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    contacts = list(db.scalars(
        select(Contact)
        .where(
            Contact.organization_id == context.organization.id,
            Contact.archived_at.is_(None),
        )
        .order_by(Contact.lead_score.desc(), Contact.created_at.desc())
        .limit(100)
    ))
    return {
        "items": [
            {
                "contact_id": str(contact.id),
                "name": contact.name,
                "score": contact.lead_score,
                "reasons": contact.score_reasons,
            }
            for contact in contacts
        ],
        "methodology": "Explainable rules using company profile, recorded lead source, recent CRM engagement and sales qualification status. No sensitive personal or financial attributes are used.",
    }
