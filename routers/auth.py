import os
import jwt
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, Depends
from database import users_collection
from schemas import User, LoginRequest, ForgotPasswordRequest, ResetPasswordRequest
from dependencies import password_hash, verify_token, check_password_history, format_doc
from schemas import ChangePasswordRequest

# prefix="/auth" → all routes here are /auth/register, /auth/login, etc.
# tags=["Auth"]  → grouped under "Auth" in /docs
router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", status_code=201)
def register(user: User):
    user_dict = user.model_dump()
    user_dict["password"] = password_hash.hash(user_dict["password"])
    try:
        users_collection.insert_one(user_dict)
    except Exception:
        raise HTTPException(status_code=400, detail="Username already exists")
    user_dict.pop("_id", None)
    user_dict.pop("password", None)
    return {"message": "User registered successfully", "user": user_dict}


@router.post("/login")
def login(user: LoginRequest):
    try:
        existed_user = users_collection.find_one({"username": user.username})
        if existed_user is None or not password_hash.verify(user.password, existed_user["password"]):
            raise HTTPException(status_code=401, detail="Invalid username or password")

        if password_hash.check_needs_rehash(existed_user["password"]):
            users_collection.update_one(
                {"username": user.username},
                {"$set": {"password": password_hash.hash(user.password)}}
            )

        token = jwt.encode(
            {"sub": existed_user["username"], "exp": datetime.now(timezone.utc) + timedelta(minutes=30)},
            os.getenv("SECRET_KEY"), algorithm="HS256"
        )
        return {"access_token": token, "token_type": "bearer"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/forgot-password")
def forgot_password(data: ForgotPasswordRequest):
    user = users_collection.find_one({"email": data.email})
    if not user:
        return {"message": "If that email exists, a reset link was sent"}

    reset_token = jwt.encode(
        {"sub": user["username"], "purpose": "password_reset",
         "exp": datetime.now(timezone.utc) + timedelta(minutes=15)},
        os.getenv("SECRET_KEY"), algorithm="HS256"
    )
    print(f"[DEV] Reset token for {user['username']}: {reset_token}")
    return {"message": "If that email exists, a reset link was sent"}


@router.post("/reset-password")
def reset_password(data: ResetPasswordRequest):
    try:
        payload = jwt.decode(data.token, os.getenv("SECRET_KEY"), algorithms=["HS256"])
        if payload.get("purpose") != "password_reset":
            raise HTTPException(status_code=400, detail="Invalid token purpose")
        username = payload["sub"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=400, detail="Reset token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=400, detail="Invalid reset token")

    user = users_collection.find_one({"username": username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    check_password_history(user, data.new_password)
    new_hash = password_hash.hash(data.new_password)
    users_collection.update_one(
        {"username": username},
        {"$set": {"password": new_hash},
         "$push": {"password_history": {"$each": [new_hash], "$slice": -5}}}
    )
    return {"message": "Password reset successfully"}


@router.post("/change-password")
def change_password(data: ChangePasswordRequest, username: str = Depends(verify_token)):
    user = users_collection.find_one({"username": username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not password_hash.verify(data.current_password, user["password"]):
        raise HTTPException(status_code=401, detail="Current password is incorrect")
    check_password_history(user, data.new_password)
    new_hash = password_hash.hash(data.new_password)
    users_collection.update_one(
        {"username": username},
        {"$set": {"password": new_hash},
         "$push": {"password_history": {"$each": [new_hash], "$slice": -5}}}
    )
    return {"message": "Password changed successfully"}
