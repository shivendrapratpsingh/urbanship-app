from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, EmailStr

from .. import adapters, security

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterBody(BaseModel):
    companyName: str
    email: EmailStr
    password: str


class LoginBody(BaseModel):
    email: EmailStr
    password: str


@router.post("/register")
def register(body: RegisterBody):
    if not body.companyName.strip() or len(body.password) < 8:
        raise HTTPException(status_code=400, detail="companyName, email, and an 8+ character password are required")

    # Emails are case-insensitive (RFC 5321 in practice, and every mail
    # provider treats them this way) — normalize so "Jane@X.com" and
    # "jane@x.com" are always the same account.
    email = body.email.strip().lower()

    if adapters.find_user_by_email(email):
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    password_hash = security.hash_password(body.password)
    user = adapters.create_user(body.companyName.strip(), email, password_hash)
    return {"token": security.sign_token(user["id"]), "companyName": user["companyName"], "email": user["email"]}


@router.post("/login")
def login(body: LoginBody):
    email = body.email.strip().lower()
    user = adapters.find_user_by_email(email)
    if not user or not security.verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return {"token": security.sign_token(user["id"]), "companyName": user["company_name"], "email": user["email"]}
