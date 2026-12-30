import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Query
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.dependencies import CurrentContext, get_current_context
from app.models import GmailConnection, OAuthState

router = APIRouter()
GMAIL_READONLY_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
TOKEN_URI = "https://oauth2.googleapis.com/token"


def _oauth_ready() -> bool:
    return bool(
        settings.google_client_id
        and settings.google_client_secret
        and settings.google_redirect_uri.startswith("https://")
        or (
            settings.app_env.lower() != "production"
            and settings.google_client_id
            and settings.google_client_secret
            and settings.google_redirect_uri.startswith("http://localhost")
        )
    ) and bool(settings.gmail_token_encryption_key)


def _fernet() -> Fernet:
    try:
        return Fernet(settings.gmail_token_encryption_key.encode("ascii"))
    except Exception:
        raise HTTPException(status_code=503, detail="Gmail token encryption is not configured correctly.")


def _flow(state: str | None = None) -> Flow:
    client_config = {
        "web": {
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": TOKEN_URI,
            "redirect_uris": [settings.google_redirect_uri],
        }
    }
    flow = Flow.from_client_config(
        client_config,
        scopes=[GMAIL_READONLY_SCOPE],
        state=state,
    )
    flow.redirect_uri = settings.google_redirect_uri
    return flow


@router.get("/gmail/status")
def gmail_status(
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    connection = db.scalar(select(GmailConnection).where(
        GmailConnection.organization_id == context.organization.id,
        GmailConnection.user_id == context.user.id,
    ))
    return {
        "connected": connection is not None,
        "email": connection.gmail_email if connection else None,
        "mode": "read-only",
        "scope": GMAIL_READONLY_SCOPE,
    }


@router.get("/gmail/connect")
def gmail_connect(
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    if not _oauth_ready():
        raise HTTPException(status_code=503, detail="Configure Google OAuth credentials and a Fernet token key before connecting Gmail.")
    state = secrets.token_urlsafe(32)
    db.add(OAuthState(
        state_hash=hashlib.sha256(state.encode()).hexdigest(),
        organization_id=context.organization.id,
        user_id=context.user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    ))
    db.commit()
    flow = _flow()
    authorization_url, _ = flow.authorization_url(
        state=state,
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    return {
        "authorization_url": authorization_url,
        "scope": GMAIL_READONLY_SCOPE,
        "expires_in_seconds": 600,
        "message": "Open the URL to grant read-only Gmail access. No messages are sent.",
    }


@router.get("/gmail/callback")
def gmail_callback(
    code: str,
    state: str,
    db: Session = Depends(get_db),
):
    if not _oauth_ready():
        raise HTTPException(status_code=503, detail="Gmail OAuth is not configured.")
    state_hash = hashlib.sha256(state.encode()).hexdigest()
    now = datetime.now(timezone.utc)
    # Consume state with one conditional update so concurrent callbacks cannot
    # both pass validation before either request commits.
    oauth_state = db.scalar(
        update(OAuthState)
        .where(
            OAuthState.state_hash == state_hash,
            OAuthState.consumed_at.is_(None),
            OAuthState.expires_at > now,
        )
        .values(consumed_at=now)
        .returning(OAuthState)
    )
    db.commit()
    if oauth_state is None:
        raise HTTPException(status_code=400, detail="OAuth state is invalid, expired or already used.")

    try:
        flow = _flow(state=state)
        flow.fetch_token(code=code)
        credentials = flow.credentials
        if not credentials.has_scopes([GMAIL_READONLY_SCOPE]):
            raise HTTPException(status_code=403, detail="Gmail read-only permission was not granted.")
        if not credentials.refresh_token:
            raise HTTPException(status_code=400, detail="Google did not return an offline refresh token. Revoke this app's access in Google Account settings and reconnect.")
        service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
        profile = service.users().getProfile(userId="me").execute()
        gmail_email = profile.get("emailAddress")
        if not gmail_email:
            raise HTTPException(status_code=502, detail="Google did not return the Gmail account address.")
        encrypted = _fernet().encrypt(credentials.refresh_token.encode()).decode()
        connection = db.scalar(select(GmailConnection).where(
            GmailConnection.organization_id == oauth_state.organization_id,
            GmailConnection.user_id == oauth_state.user_id,
        ))
        if connection is None:
            connection = GmailConnection(
                organization_id=oauth_state.organization_id,
                user_id=oauth_state.user_id,
                gmail_email=gmail_email,
                encrypted_refresh_token=encrypted,
                scopes=GMAIL_READONLY_SCOPE,
            )
            db.add(connection)
        else:
            connection.gmail_email = gmail_email
            connection.encrypted_refresh_token = encrypted
            connection.scopes = GMAIL_READONLY_SCOPE
        db.commit()
        return {
            "connected": True,
            "email": gmail_email,
            "scope": GMAIL_READONLY_SCOPE,
            "message": "Gmail connected with read-only permissions. You can close this page.",
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        # Do not return provider exception details, auth codes or tokens to the browser.
        raise HTTPException(status_code=502, detail="Gmail authorization could not be completed.")


@router.get("/gmail/messages")
def list_gmail_messages(
    q: str = Query(default="", max_length=200),
    limit: int = Query(default=15, ge=1, le=25),
    context: CurrentContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    connection = db.scalar(select(GmailConnection).where(
        GmailConnection.organization_id == context.organization.id,
        GmailConnection.user_id == context.user.id,
    ))
    if connection is None:
        raise HTTPException(status_code=404, detail="Connect a Gmail account first.")
    try:
        refresh_token = _fernet().decrypt(connection.encrypted_refresh_token.encode()).decode()
        credentials = Credentials(
            token=None,
            refresh_token=refresh_token,
            token_uri=TOKEN_URI,
            client_id=settings.google_client_id,
            client_secret=settings.google_client_secret,
            scopes=[GMAIL_READONLY_SCOPE],
        )
        credentials.refresh(GoogleRequest())
        service = build("gmail", "v1", credentials=credentials, cache_discovery=False)
        response = service.users().messages().list(
            userId="me",
            q=q or None,
            maxResults=limit,
        ).execute()
        messages = []
        for item in response.get("messages", []):
            metadata = service.users().messages().get(
                userId="me",
                id=item["id"],
                format="metadata",
                metadataHeaders=["From", "Subject", "Date"],
            ).execute()
            headers = {
                header["name"].lower(): header["value"]
                for header in metadata.get("payload", {}).get("headers", [])
            }
            messages.append({
                "id": metadata.get("id"),
                "thread_id": metadata.get("threadId"),
                "from": headers.get("from", ""),
                "subject": headers.get("subject", "(no subject)"),
                "date": headers.get("date", ""),
                "snippet": metadata.get("snippet", ""),
            })
        return {"messages": messages, "read_only": True}
    except InvalidToken:
        raise HTTPException(status_code=503, detail="Stored Gmail connection could not be decrypted. Reconnect the account.")
    except Exception:
        # No email body, OAuth response, token or provider error is included in logs or response.
        raise HTTPException(status_code=502, detail="Gmail metadata could not be retrieved.")
