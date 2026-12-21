from datetime import timedelta
import hashlib
import secrets

SESSION_COOKIE_NAME = "tasktracker_session"
SESSION_LIFETIME = timedelta(days=30)

def generate_session_token() -> str:
    return secrets.token_urlsafe(32)

def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def hash_invitation_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()