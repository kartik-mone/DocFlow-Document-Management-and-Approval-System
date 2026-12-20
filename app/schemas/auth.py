from typing import Literal   # Literal limits a value to a fixed list of choices

# BaseModel validates request data, EmailStr checks email format,
# Field adds rules, model_validator checks several fields together
from pydantic import BaseModel, EmailStr, Field, model_validator


# Request body for POST /auth/signup
class Signup(BaseModel):
    first_name: str = Field(min_length=1)      # cannot be empty
    last_name: str = Field(min_length=1)       # cannot be empty
    email: EmailStr                            # must look like a valid email
    password: str = Field(min_length=8)        # at least 8 characters
    confirm_password: str


    # mode="after": runs after all the fields above pass their own checks
    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            # FastAPI turns this into a 422 error
            raise ValueError("Passwords do not match")
        return self



# Request body for POST /auth/login
class Login(BaseModel):
    identifier: str   # email OR employee ID
    password: str



# Request body for rejecting a document: a short reason is required
class Reject(BaseModel):
    message: str = Field(min_length=5, max_length=200)


# Request body for an admin changing a user
class UserUpdate(BaseModel):
    role: Literal["admin", "manager", "employee"]   # no other value is accepted
    is_active: bool = True                          # False deactivates the account