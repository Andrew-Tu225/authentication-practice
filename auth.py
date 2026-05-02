import os
import urllib.parse

import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select

from database import get_session
from models import User, UserCreate, UserLogin, UserResponse
from security import create_access_token, get_password_hash, verify_password

load_dotenv()

router = APIRouter(prefix="/auth", tags=["Authentication"])

client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID")
client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET")
oauth2_redirect_url = os.getenv("GOOGLE_REDIRECT_URI")
oauth2_scope = os.getenv("SCOPE")


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
def register(new_user: UserCreate, session: Session = Depends(get_session)):
    """
    Register a new user account.

    - **username**: must be unique
    - **email**: must be unique
    - **password**: minimum 8 characters

    Returns the created user. Raises 400 if username/email is taken or password is too short.
    """
    username_statement = select(User).where(User.username == new_user.username)
    email_statement = select(User).where(User.email == new_user.email)

    existing_username = session.exec(username_statement).first()
    existing_email = session.exec(email_statement).first()

    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="username already existed, choose another username",
        )

    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="email already existed, choose another email",
        )

    if len(new_user.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="password has to have at least 8 characters",
        )

    hash_password = get_password_hash(new_user.password)

    user = User(
        username=new_user.username, email=new_user.email, hashed_password=hash_password
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    return user


@router.post("/login", status_code=status.HTTP_200_OK)
def login(login_user: UserLogin, session: Session = Depends(get_session)):
    """
    Authenticate a user with username and password.

    Returns a JWT bearer token on success. Raises 401 if credentials are invalid.
    """
    get_user_statement = select(User).where(User.username == login_user.username)
    user = session.exec(get_user_statement).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="userame or password is incorrect, please try again",
        )
    elif not verify_password(login_user.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="userame or password is incorrect, please try again",
        )
    else:
        access_token = create_access_token({"sub": user.username})
        return {"access_token": access_token, "token_type": "bearer"}


@router.get("/google/oauth2/login")
async def google_oauth_login():
    """
    Initiate Google OAuth2 login flow.

    Redirects the browser to Google's authorization page. After the user grants
    permission, Google redirects back to the configured callback URL with an
    authorization code.
    """
    params = {
        "client_id": client_id,
        "response_type": "code",
        "scope": oauth2_scope,
        "redirect_uri": oauth2_redirect_url,
        "access_type": "offline",
    }

    url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?{urllib.parse.urlencode(params)}"
    )
    return RedirectResponse(url)


@router.get("/google/callback")
async def google_oauth2_callback(code: str, session: Session = Depends(get_session)):
    """
    Handle the Google OAuth2 callback after user authorization.

    Exchanges the authorization code for an access token, fetches the user's
    Google profile, and creates a local account if one does not exist.

    - **code**: authorization code provided by Google

    Returns a JWT bearer token.
    """
    token_url = "https://oauth2.googleapis.com/token"
    data = {
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": oauth2_redirect_url,
        "grant_type": "authorization_code",
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(token_url, data=data)
        token_data = response.json()

    user_info_url = "https://www.googleapis.com/oauth2/v3/userinfo"
    header = {"Authorization": f"Bearer {token_data['access_token']}"}

    async with httpx.AsyncClient() as client:
        user_info_response = await client.post(user_info_url, headers=header)
        user_data = user_info_response.json()

    email = user_data["email"]
    statement = select(User).where(User.email == email)
    user = session.exec(statement).first()

    if not user:
        user = User(username=email, email=email, hashed_password="OAUTH_USER")
        session.add(user)
        session.commit()
        session.refresh(user)

    access_token = create_access_token({"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer"}
