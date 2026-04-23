from sqlmodel import SQLModel, Field

class UserBase(SQLModel):
    username: str = Field(index=True, unique=True)

class UserCreate(UserBase):
    email: str = Field(unique=True)
    password: str = Field(min_length=8)

class UserLogin(UserBase):
    password: str = Field(min_length=8)

class UserResponse(UserBase):
    id: int

class User(SQLModel, table=True):
    id: int = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    email: str = Field(unique=True)
    hashed_password: str