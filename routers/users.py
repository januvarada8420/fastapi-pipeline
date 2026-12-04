from fastapi import APIRouter, HTTPException, Depends
from pymongo import ASCENDING
from database import users_collection
from dependencies import verify_token, format_doc

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/")
def get_users(skip: int = 0, limit: int = 10, username: str = Depends(verify_token)):
    total  = users_collection.count_documents({})
    cursor = users_collection.find().sort("username", ASCENDING).skip(skip).limit(limit)
    users  = []
    for u in cursor:
        u.pop("password", None)
        users.append(format_doc(u))
    return {"total": total, "skip": skip, "limit": limit, "users": users}


@router.get("/{target_username}")
def get_user(target_username: str, username: str = Depends(verify_token)):
    user = users_collection.find_one({"username": target_username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.pop("password", None)
    return format_doc(user)


@router.delete("/{target_username}")
def delete_user(target_username: str, username: str = Depends(verify_token)):
    result = users_collection.find_one_and_delete({"username": target_username})
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": f"User '{target_username}' deleted"}
