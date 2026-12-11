import os
import json
import hmac
import base64
import hashlib
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from .database import get_db
from .models import AdminUser

SECRET_KEY = os.getenv("SECRET_KEY", "local-dev-secret-change-before-deploy")
ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token")

def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")

def _unb64url(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))

def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000)
    return "pbkdf2_sha256$310000$%s$%s" % (
        _b64url(salt), _b64url(digest)
    )

def verify_password(password: str, hashed: str) -> bool:
    try:
        scheme, rounds, salt, expected = hashed.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), _unb64url(salt), int(rounds))
        return hmac.compare_digest(actual, _unb64url(expected))
    except (ValueError, TypeError):
        return False

def create_access_token(subject: str):
    now = datetime.now(timezone.utc)
    payload = {"sub": subject, "iat": int(now.timestamp()),
               "exp": int((now + timedelta(minutes=ACCESS_TOKEN_MINUTES)).timestamp())}
    header = {"alg": ALGORITHM, "typ": "JWT"}
    head = _b64url(json.dumps(header, separators=(",", ":")).encode())
    body = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{head}.{body}".encode("ascii")
    signature = hmac.new(SECRET_KEY.encode(), signing_input, hashlib.sha256).digest()
    return f"{head}.{body}.{_b64url(signature)}"

def _decode_token(token: str):
    head, body, signature = token.split(".")
    signing_input = f"{head}.{body}".encode("ascii")
    expected = hmac.new(SECRET_KEY.encode(), signing_input, hashlib.sha256).digest()
    if not hmac.compare_digest(expected, _unb64url(signature)):
        raise ValueError("Invalid signature")
    header = json.loads(_unb64url(head))
    payload = json.loads(_unb64url(body))
    if header.get("alg") != ALGORITHM or int(payload.get("exp", 0)) <= int(datetime.now(timezone.utc).timestamp()):
        raise ValueError("Invalid or expired token")
    return payload

def get_current_admin(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    error = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Недействительный токен", headers={"WWW-Authenticate":"Bearer"})
    try:
        username = _decode_token(token).get("sub")
        if not username:
            raise error
    except Exception:
        raise error
    user = db.query(AdminUser).filter(AdminUser.username == username, AdminUser.is_active == True).first()
    if not user:
        raise error
    return user
