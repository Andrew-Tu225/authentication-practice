from fastapi import Depends, FastAPI
from contextlib import asynccontextmanager

from database import create_db_and_tables
from auth import router as auth_router
from models import UserResponse
from security import get_current_user

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Run the table creation logic
    create_db_and_tables()
    yield

app = FastAPI(lifespan=lifespan)

app.include_router(auth_router)

@app.get("/")
def root():
    return {"message": "Welcome to the Secure API"}

@app.get("/profile")
def get_profile(user:UserResponse = Depends(get_current_user)):
    return user