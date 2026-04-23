from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from models import UserCreate, User, UserLogin, UserResponse
from database import get_session
from security import get_password_hash, verify_password, create_access_token

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(new_user: UserCreate, session: Session = Depends(get_session)):
    username_statement = select(User).where(User.username==new_user.username)
    email_statement = select(User).where(User.email==new_user.email)

    existing_username = session.exec(username_statement).first()
    existing_email = session.exec(email_statement).first()

    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail = "username already existed, choose another username"
        )
    
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail = "email already existed, choose another email"
        )
    
    if len(new_user.password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail = "password has to have at least 8 characters"
        )
    
    hash_password = get_password_hash(new_user.password)

    user = User(
        username=new_user.username,
        email=new_user.email,
        hashed_password=hash_password
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    return user

@router.post("/login", status_code=status.HTTP_200_OK)
def login(login_user: UserLogin, session: Session = Depends(get_session)):
    get_user_statement = select(User).where(User.username==login_user.username)
    user = session.exec(get_user_statement).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="userame or password is incorrect, please try again"
        )
    elif not verify_password(login_user.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="userame or password is incorrect, please try again"
        )
    else:
        access_token = create_access_token({"sub": user.username})
        return {"access_token": access_token, "token_type": "bearer"}
