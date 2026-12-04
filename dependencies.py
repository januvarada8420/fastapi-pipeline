import os
import jwt
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pwdlib import PasswordHash
from database import users_collection

security      = HTTPBearer()
password_hash = PasswordHash.recommended()

def format_doc(doc: dict) -> dict:
    # converts MongoDB ObjectId → plain string "id" for JSON response
    doc["id"] = str(doc.pop("_id"))
    return doc

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    # decodes Bearer token and returns the username, raises 401 if invalid
    try:
        payload = jwt.decode(credentials.credentials, os.getenv("SECRET_KEY"), algorithms=["HS256"])
        return payload["sub"]
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired — please log in again")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def check_password_history(user: dict, new_plain: str) -> None:
    # rejects new password if it matches any of the last 5 stored hashes
    for old_hash in user.get("password_history", []):
        if password_hash.verify(new_plain, old_hash):
            raise HTTPException(status_code=400, detail="Cannot reuse last 5 passwords")
