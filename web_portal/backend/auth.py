"""
Health360 Multi-Role Authentication & Credential Engine
Supports Roles: 'doctor', 'nurse', 'patient'
Auto-generates secure credentials and enforces Row-Level Security (RLS).
"""

import os
import json
import secrets
import string
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# Secret key & JWT config
SECRET_KEY = os.environ.get("HEALTH360_JWT_SECRET", "health360_enterprise_secure_jwt_secret_key_2026")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

USERS_DB_PATH = os.path.join(os.path.dirname(__file__), "users_db.json")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def generate_secure_password(length: int = 12) -> str:
    """Generates an auto-generated high-entropy password for new patients/staff."""
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    # Ensure at least one uppercase, lowercase, digit, and special char
    pwd = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice("!@#$%^&*")
    ]
    pwd += [secrets.choice(alphabet) for _ in range(length - 4)]
    secrets.SystemRandom().shuffle(pwd)
    return "".join(pwd)


def load_users() -> Dict[str, Any]:
    if os.path.exists(USERS_DB_PATH):
        try:
            with open(USERS_DB_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    # Default Pre-Seeded Users
    default_users = {
        "dr.smith": {
            "username": "dr.smith",
            "full_name": "Dr. Ronald Smith, MD",
            "email": "dr.smith@health360.org",
            "role": "doctor",
            "doctor_id": "DOC_00001",
            "patient_id": None,
            "department": "Cardiology",
            "hashed_password": hash_password("Doctor@Health360"),
            "created_at": "2026-01-01T00:00:00"
        },
        "nurse.sarah": {
            "username": "nurse.sarah",
            "full_name": "Nurse Sarah Jenkins, RN",
            "email": "nurse.sarah@health360.org",
            "role": "nurse",
            "doctor_id": None,
            "patient_id": None,
            "department": "Internal Medicine",
            "hashed_password": hash_password("Nurse@Health360"),
            "created_at": "2026-01-01T00:00:00"
        },
        "pat.john": {
            "username": "pat.john",
            "full_name": "Johnathan Doe",
            "email": "johndoe@example.com",
            "role": "patient",
            "doctor_id": None,
            "patient_id": "PAT_00001",
            "department": None,
            "hashed_password": hash_password("Patient@Health360"),
            "created_at": "2026-01-01T00:00:00"
        }
    }
    save_users(default_users)
    return default_users


def save_users(users: Dict[str, Any]) -> None:
    with open(USERS_DB_PATH, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    token = credentials.credentials
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    users = load_users()
    user = users.get(username)
    if user is None:
        raise credentials_exception
    return user


def require_roles(allowed_roles: List[str]):
    def role_checker(current_user: Dict[str, Any] = Depends(get_current_user)):
        if current_user.get("role") not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access forbidden: requires one of roles {allowed_roles}"
            )
        return current_user
    return role_checker
