"""Register, sign in, and manage your own profile."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import schemas
from app.api.deps import current_user
from app.database import get_db
from app.models import User
from app.security import create_token
from app.services import users

router = APIRouter(prefix="/api", tags=["account"])


def _auth_response(user: User) -> schemas.AuthOut:
    return schemas.AuthOut(token=create_token(user.username), user=schemas.UserOut.model_validate(user))


@router.post("/auth/register", response_model=schemas.AuthOut, status_code=201)
def register(body: schemas.RegisterIn, db: Session = Depends(get_db)):
    try:
        user = users.create_user(db, body.username, body.password, body.display_name)
    except users.UsernameTaken:
        raise HTTPException(status_code=409, detail="That username is taken.")
    return _auth_response(user)


@router.post("/auth/login", response_model=schemas.AuthOut)
def login(body: schemas.LoginIn, db: Session = Depends(get_db)):
    try:
        user = users.authenticate(db, body.username, body.password)
    except users.InvalidCredentials:
        raise HTTPException(status_code=401, detail="Wrong username or password.")
    return _auth_response(user)


@router.get("/me", response_model=schemas.UserOut)
def read_me(user: User = Depends(current_user)):
    return user


@router.patch("/me", response_model=schemas.UserOut)
def update_me(body: schemas.ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return users.update_profile(db, user, body.display_name, body.bio)


@router.post("/me/password", status_code=204)
def change_password(body: schemas.PasswordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        users.change_password(db, user, body.current_password, body.new_password)
    except users.InvalidCredentials:
        raise HTTPException(status_code=400, detail="Current password is wrong.")
