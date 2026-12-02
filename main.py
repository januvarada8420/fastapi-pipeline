# ============================================================
# IMPORTS
# ============================================================

# os — access environment variables set by load_dotenv()
import os

# contextmanager — used to define FastAPI lifespan (startup/shutdown logic)
from contextlib import asynccontextmanager

# datetime — build token expiry timestamps
# timedelta — represent a duration (e.g. 24 hours)
# timezone  — make datetimes timezone-aware (UTC)
from datetime import datetime, timedelta, timezone

# Optional — marks a field as not required (can be None)
from typing import Optional

# FastAPI  — creates the web application instance
# HTTPException — raises HTTP error responses (404, 401, etc.)
# Depends   — injects shared logic (e.g. token verification) into routes
from fastapi import FastAPI, HTTPException, Depends

# CORSMiddleware — allows the browser (frontend on a different domain/port)
# to call this API; required when frontend and backend are on different servers
from fastapi.middleware.cors import CORSMiddleware

# HTTPBearer — extracts Bearer token from the Authorization header
# HTTPAuthorizationCredentials — holds the extracted token value
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# MongoClient — opens a connection to a MongoDB server or Atlas cluster
# ASCENDING   — sort direction constant (1) for pymongo queries
from pymongo import MongoClient, ASCENDING, DESCENDING

# ObjectId        — MongoDB's unique document identifier type (24-char hex string)
# ObjectId.is_valid(str) — validates that a string is a legal ObjectId before converting
# ObjectId(str)   — converts a hex string like "64a1f..." into a real ObjectId for queries
from bson import ObjectId

# load_dotenv — reads key=value pairs from .env into os.environ
from dotenv import load_dotenv

# BaseModel — base class; every schema inherits from it
# Field     — adds validation rules and metadata to a schema field
# field_validator — decorator to write custom validation logic per field
from pydantic import BaseModel, Field, field_validator

# PasswordHash — creates a hasher configured for the argon2 algorithm
from pwdlib import PasswordHash

# jwt — encodes/decodes JSON Web Tokens
import jwt


# ============================================================
# CONFIGURATION
# ============================================================

# load_dotenv() — reads .env file and populates os.environ
# Must be called before os.getenv() to ensure variables are available
load_dotenv()

# os.getenv(key) — returns the value of an environment variable, or None
uri    = os.getenv("MONGODB_URI")    # MongoDB Atlas connection string
secret = os.getenv("SECRET_KEY")     # secret used to sign/verify JWT tokens


# ============================================================
# DATABASE SETUP
# ============================================================

# MongoClient(uri) — establishes a connection to MongoDB Atlas
# The connection is reused for the lifetime of the app (connection pooling)
uri = "mongodb+srv://admin:admin@cluster0.zylqbe3.mongodb.net/"
client = MongoClient(uri)

# client["name"] — selects (or creates) a database by name
db = client["user_database"]

# db["name"] — selects (or creates) a collection (like a SQL table)
users_collection    = db["users"]
students_collection = db["students"]

# Indexes are created in the lifespan startup handler below
# (not here — avoids blocking app startup if MongoDB is unreachable)


# ============================================================
# PASSWORD HASHING  (pwdlib)
# ============================================================

# PasswordHash.recommended() — returns a hasher using the best available
# algorithm (argon2id by default); settings auto-tune to the CPU
password_hash = PasswordHash.recommended()

# password_hash.hash(plain)         — hashes a plain-text password
# password_hash.verify(plain, hash) — returns True if plain matches hash
# password_hash.check_needs_rehash(hash) — True if hash should be upgraded
#   e.g. if argon2 parameters changed, re-hash on next successful login


# ============================================================
# APP & SECURITY SETUP  (FastAPI)
# ============================================================

# ============================================================
# LIFESPAN  (startup / shutdown)
# ============================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Purpose: Run setup code once when the app starts, and cleanup when it stops.
    - yield separates startup (before) from shutdown (after)
    - create_index runs here so the app starts even if MongoDB is briefly slow
    - create_index(field, unique=True) — builds an index; safe to call multiple
      times (MongoDB skips it silently if the index already exists)
    """
    # --- STARTUP ---
    try:
        users_collection.create_index("username",    unique=True)
        students_collection.create_index("student_id", unique=True)
        print("✓ MongoDB connected and indexes ready")
    except Exception as e:
        # App still starts — but fix your Atlas IP whitelist before using DB routes
        print(f"⚠ MongoDB connection failed at startup: {e}")
    yield
    # --- SHUTDOWN ---
    client.close()   # cleanly close the MongoDB connection pool


# FastAPI() — creates the ASGI application; all routes attach to this
app = FastAPI(
    title="Student Management API",
    description="FastAPI + MongoDB Atlas with JWT authentication",
    version="1.0.0",
    lifespan=lifespan   # connect startup/shutdown logic
)

# CORSMiddleware — must be added immediately after app creation
# allow_origins: list of domains allowed to call this API from the browser
#   "*" = any domain (dev only). In production set to your actual domain/IP.
#   os.getenv("CORS_ORIGINS") reads comma-separated origins from .env
#   e.g. CORS_ORIGINS=http://your-ec2-ip,https://yourdomain.com
cors_origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins     = cors_origins,   # which domains can call the API
    allow_credentials = True,           # allow cookies / Authorization headers
    allow_methods     = ["*"],           # allow GET, POST, PUT, DELETE, etc.
    allow_headers     = ["*"],           # allow Content-Type, Authorization, etc.
)

# HTTPBearer() — a security scheme that reads the Authorization header
# and extracts the token from "Bearer <token>"
security = HTTPBearer()


# ============================================================
# SCHEMAS  (Pydantic)
# ============================================================

EMAIL_PATTERN = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

# BaseModel — Pydantic base class; validates data on assignment
# Field(...)    — ... means required; add min_length, max_length, pattern etc.
# Field(None)   — None means optional (can be omitted)

class User(BaseModel):
    # str fields with length constraints
    username: str = Field(..., min_length=2,  max_length=100)
    email:    str = Field(..., pattern=EMAIL_PATTERN)
    password: str = Field(..., min_length=6,  max_length=100)

    # field_validator — custom validation logic run after type checking
    # mode="before" means it runs before Pydantic's own validation
    @field_validator("username")
    @classmethod
    def username_no_spaces(cls, v: str) -> str:
        # reject usernames that contain spaces
        if " " in v:
            raise ValueError("Username must not contain spaces")
        return v.lower()   # normalize to lowercase before storing


class LoginRequest(BaseModel):
    # simple schema — no extra validation needed for login fields
    username: str
    password: str


class Student(BaseModel):
    student_id: str           = Field(..., min_length=1,  max_length=20)
    name:       str           = Field(..., min_length=2,  max_length=100)
    email:      str           = Field(..., pattern=EMAIL_PATTERN)
    grade:      str           = Field(..., min_length=1,  max_length=10)
    # Optional field — not required; defaults to None if not provided
    phone:      Optional[str] = Field(None, max_length=20)


class StudentUpdate(BaseModel):
    # All fields optional — only provided fields will be updated (PATCH style)
    name:  Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[str] = Field(None, pattern=EMAIL_PATTERN)
    grade: Optional[str] = Field(None, min_length=1, max_length=10)
    phone: Optional[str] = Field(None, max_length=20)

class ForgotPasswordRequest(BaseModel):
    # user submits their registered email to request a reset token
    email: str = Field(..., pattern=EMAIL_PATTERN)

class ResetPasswordRequest(BaseModel):
    # user submits the token they received + their new password
    token:        str
    new_password: str = Field(..., min_length=6, max_length=100)

class ChangePasswordRequest(BaseModel):
    # authenticated user submits current password + desired new password
    current_password: str
    new_password:     str = Field(..., min_length=6, max_length=100)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def format_doc(doc: dict) -> dict:
    """
    Purpose: MongoDB stores documents with an _id field (ObjectId type).
    ObjectId is not JSON serializable, so we convert it to a string
    and rename it to "id" before returning it in an API response.

    .pop("_id") — removes the _id key from the dict and returns its value
    str(...)    — converts ObjectId to its hex string representation
    """
    doc["id"] = str(doc.pop("_id"))
    return doc


def create_token(username: str) -> str:
    """
    Purpose: Build and sign a JWT token that proves a user is logged in.

    jwt.encode(payload, secret, algorithm)
      - payload  : dict of claims ("sub" = subject = username, "exp" = expiry)
      - secret   : the SECRET_KEY from .env — used to sign the token
      - algorithm: HS256 = HMAC-SHA256, a symmetric signing algorithm
      - returns  : a string token (header.payload.signature)

    datetime.now(timezone.utc) — current time in UTC (timezone-aware)
    timedelta(hours=24)        — duration object representing 24 hours
    Adding them together gives the expiry timestamp.
    """
    payload = {
        "sub": username,
        "iat": datetime.now(timezone.utc),                        # issued at
        "exp": datetime.now(timezone.utc) + timedelta(hours=24)   # expires in 24h
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """
    Purpose: FastAPI dependency — called automatically on every protected route.
    Reads the Bearer token from the Authorization header, decodes it,
    and returns the username stored inside. Raises 401 if invalid.

    Depends(security)  — FastAPI extracts the Bearer token automatically
    jwt.decode(...)    — verifies the signature and expiry, then returns payload
    payload["sub"]     — the username we stored in create_token()

    jwt.ExpiredSignatureError — raised when the token's "exp" is in the past
    jwt.InvalidTokenError     — raised for bad signature, missing fields, etc.
    """
    try:
        payload = jwt.decode(credentials.credentials, secret, algorithms=["HS256"])
        return payload["sub"]   # return username to the route function
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired — please log in again")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


def _check_password_history(user: dict, new_plain_password: str) -> None:
    """
    Purpose: Reject new_plain_password if it matches any of the last 5 stored hashes.

    user.get("password_history", [])        — read history array; default empty list
    password_hash.verify(plain, old_hash)   — True if plain matches a previous hash
    raise HTTPException(400)                — block the password change
    """
    history = user.get("password_history", [])   # list of up to 5 old hashed passwords
    for old_hash in history:
        if password_hash.verify(new_plain_password, old_hash):
            raise HTTPException(
                status_code=400,
                detail="New password cannot be one of your last 5 passwords"
            )


# ============================================================
# AUTH ENDPOINTS  (public — no token required)
# ============================================================

@app.get("/")
def health_check():
    """
    Purpose: Quick check that the API is running.
    datetime.now().isoformat() — returns current time as an ISO 8601 string
    """
    return {
        "status": "running",
        "time":   datetime.now(timezone.utc).isoformat()
    }


@app.post("/register", status_code=201)
def register(user: User):
    """
    Purpose: Create a new user account.

    user.model_dump()          — converts Pydantic model → plain dict
    password_hash.hash(plain)  — hashes the password before storing
    insert_one(doc)            — inserts one document into the collection
                                 MongoDB adds _id to the dict in-place

    status_code=201 — HTTP 201 Created is the correct code for a new resource
    """
    user_dict = user.model_dump()
    user_dict["password"] = password_hash.hash(user_dict["password"])

    try:
        users_collection.insert_one(user_dict)
    except Exception:
        raise HTTPException(status_code=400, detail="Username already exists")

    user_dict.pop("_id", None)       # remove MongoDB ObjectId (not serializable)
    user_dict.pop("password", None)  # never return a password in a response
    return {"message": "User registered successfully", "user": user_dict}


@app.post("/login")
def login(user: LoginRequest):
    """
    Purpose: Authenticate a user and return a JWT token.

    find_one({"username": user.username})  — looks up the user in MongoDB by username
    existed_user                           — the matching document from MongoDB (or None)
    password_hash.verify(plain, hashed)    — compares entered password against stored hash
    jwt.encode(payload, key, algorithm)    — builds and signs the JWT token
      "sub"  — subject (username stored inside the token)
      "exp"  — expiry time (30 minutes from now)
    """
    try:
        # find_one — returns the user document from MongoDB, or None if not found
        existed_user = users_collection.find_one({"username": user.username})

        # existed_user["username"], existed_user["password"] — fields from the DB record
        if existed_user is None or not password_hash.verify(user.password, existed_user["password"]):
            return HTTPException(status_code=401, detail="username or password not matches")

        # re-hash if the argon2 parameters have been upgraded since last login
        if password_hash.check_needs_rehash(existed_user["password"]):
            users_collection.update_one(
                {"username": user.username},
                {"$set": {"password": password_hash.hash(user.password)}}
            )

        # readable username (e.g. "Jana") + secret key → unreadable signed token
        token = jwt.encode(
            {
                "sub": existed_user["username"],
                "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
            },
            os.getenv("SECRET_KEY"),
            algorithm="HS256"
        )
        return {"access_token": token, "token_type": "bearer"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================
# USER ENDPOINTS  (protected — valid JWT required)
# ============================================================

@app.get("/users")
def get_users(
    skip:  int = 0,     # number of records to skip (for pagination)
    limit: int = 10,    # max records to return per page
    username: str = Depends(verify_token)
):
    """
    Purpose: Return a paginated list of all users (passwords excluded).

    .find()           — returns a cursor over all documents in the collection
    .skip(n)          — skip the first n results (pagination offset)
    .limit(n)         — return at most n results
    .sort(field, dir) — order results (ASCENDING = A→Z, DESCENDING = Z→A)
    count_documents() — returns total count matching a filter
    """
    total  = users_collection.count_documents({})   # total user count
    cursor = (
        users_collection
        .find()
        .sort("username", ASCENDING)   # alphabetical order
        .skip(skip)
        .limit(limit)
    )
    users = []
    for u in cursor:
        u.pop("password", None)        # strip password from every record
        users.append(format_doc(u))

    return {"total": total, "skip": skip, "limit": limit, "users": users}


@app.get("/users/{target_username}")
def get_user(target_username: str, username: str = Depends(verify_token)):
    """
    Purpose: Return a single user by username.
    find_one(filter) — returns None if no document matches the filter
    """
    user = users_collection.find_one({"username": target_username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.pop("password", None)
    return format_doc(user)


@app.delete("/users/{target_username}")
def delete_user(target_username: str, username: str = Depends(verify_token)):
    """
    Purpose: Delete a user by username.
    find_one_and_delete(filter) — atomically finds and removes the document;
                                  returns the deleted doc, or None if not found
    """
    result = users_collection.find_one_and_delete({"username": target_username})
    if not result:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": f"User '{target_username}' deleted"}


# ============================================================
# STUDENT ENDPOINTS  (protected — valid JWT required)
# ============================================================

@app.post("/students", status_code=201)
def create_student(student: Student, username: str = Depends(verify_token)):
    """
    Purpose: Add a new student record.
    model_dump() — converts Pydantic model → plain dict for MongoDB insertion
    insert_one() — inserts the document; raises on duplicate key (unique index)
    """
    student_dict = student.model_dump()
    try:
        students_collection.insert_one(student_dict)
    except Exception:
        raise HTTPException(status_code=400, detail="Student ID already exists")
    return {"message": "Student created", "student": format_doc(student_dict)}


@app.get("/students")
def get_students(
    skip:  int = 0,
    limit: int = 10,
    grade: Optional[str] = None,       # optional filter by grade
    sort_by: str = "name",             # field to sort by
    username: str = Depends(verify_token)
):
    """
    Purpose: Return a paginated, optionally filtered list of students.

    filter dict   — empty {} matches all; {"grade": grade} filters by grade
    .sort()       — sort by any field passed as a query parameter
    .skip/.limit  — pagination
    count_documents(filter) — total matching the same filter (for pagination meta)
    """
    filter_query = {"grade": grade} if grade else {}

    total  = students_collection.count_documents(filter_query)
    cursor = (
        students_collection
        .find(filter_query)
        .sort(sort_by, ASCENDING)
        .skip(skip)
        .limit(limit)
    )
    students = [format_doc(s) for s in cursor]
    return {"total": total, "skip": skip, "limit": limit, "students": students}


@app.get("/students/stats/grades")
def grade_summary(username: str = Depends(verify_token)):
    """
    Purpose: Return a count of students per grade using MongoDB aggregation.

    aggregate(pipeline) — runs a sequence of transformation stages:
      $group  — groups documents by a field and computes aggregates
      $count  — number of documents per group
      $sort   — orders the result
    """
    pipeline = [
        {"$group": {"_id": "$grade", "count": {"$sum": 1}}},  # group by grade
        {"$sort":  {"_id": ASCENDING}}                         # sort A→Z
    ]
    result = list(students_collection.aggregate(pipeline))
    return {"grade_summary": [{"grade": r["_id"], "count": r["count"]} for r in result]}

# get request
@app.get("/studentsList")
def get_students():
    records = collection.find()
    return [format_student(record) for record in records]
@app.get("/students/{student_id}")
def get_student(student_id: str, username: str = Depends(verify_token)):
    """
    Purpose: Return a single student by MongoDB's internal _id (ObjectId).

    ObjectId.is_valid(str)   — validates the string is a 24-char hex ObjectId
                               prevents a crash if the caller passes a bad value
    ObjectId(str)            — converts hex string → ObjectId for the query
                               MongoDB stores _id as ObjectId, not plain string
    find_one({"_id": ...})   — looks up the document by MongoDB's internal ID
    """
    if not ObjectId.is_valid(student_id):
        raise HTTPException(status_code=404, detail="Invalid Object ID")

    record = students_collection.find_one({"_id": ObjectId(student_id)})
    if record is None:
        raise HTTPException(status_code=404, detail="Student Not Existed")

    return format_doc(record)


@app.put("/students/{student_id}", status_code=200)
def update_student(student_id: str, student: Student, username: str = Depends(verify_token)):
    """
    Purpose: Fully replace a student record (all fields required).

    find_one_and_update(filter, update, return_document=True)
      - filter          : which document to update
      - {"$set": dict}  : only updates the specified fields (leaves others intact)
      - return_document : True → return the updated doc; False → return old doc
    """
    result = students_collection.find_one_and_update(
        {"student_id": student_id},
        {"$set": student.model_dump()},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"message": "Student updated", "student": format_doc(result)}


@app.patch("/students/{student_id}")
def partial_update_student(student_id: str, student: StudentUpdate, username: str = Depends(verify_token)):
    """
    Purpose: Partially update a student — only send the fields you want to change.

    model_dump(exclude_none=True) — omits fields that were not provided (None)
    This prevents overwriting existing data with None values.
    $set with partial dict — only the provided keys are updated in MongoDB
    """
    updates = student.model_dump(exclude_none=True)   # only keep provided fields
    if not updates:
        raise HTTPException(status_code=400, detail="No fields provided to update")

    result = students_collection.find_one_and_update(
        {"student_id": student_id},
        {"$set": updates},
        return_document=True
    )
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"message": "Student partially updated", "student": format_doc(result)}


@app.delete("/students/{student_id}")
def delete_student(student_id: str, username: str = Depends(verify_token)):
    """
    Purpose: Delete a student by their student_id.
    """
    result = students_collection.find_one_and_delete({"student_id": student_id})
    if not result:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"message": f"Student '{student_id}' deleted"}


# ============================================================
# PASSWORD RESET ENDPOINTS  (public — no token required)
# ============================================================

@app.post("/forgot-password")
def forgot_password(data: ForgotPasswordRequest):
    """
    Purpose: Generate a short-lived JWT reset token for a registered email.

    find_one({"email": ...})   — look up user by email address
    jwt.encode()               — build and sign the reset token (15 min expiry)
    "purpose": "password_reset"— extra claim to prevent this token being used to log in
    timedelta(minutes=15)      — token is only valid for 15 minutes

    Security: always return 200 whether the email exists or not.
    Returning 404 would let attackers discover which emails are registered.
    """
    user = users_collection.find_one({"email": data.email})
    if not user:
        return {"message": "If that email exists, a reset link was sent"}

    reset_token = jwt.encode(
        {
            "sub":     user["username"],
            "purpose": "password_reset",                                    # prevents reuse as login token
            "exp":     datetime.now(timezone.utc) + timedelta(minutes=15)   # expires in 15 minutes
        },
        os.getenv("SECRET_KEY"),
        algorithm="HS256"
    )

    # TODO: replace print with actual email sending (BackgroundTasks + SMTP/SendGrid)
    print(f"[DEV] Reset token for {user['username']}: {reset_token}")

    return {"message": "If that email exists, a reset link was sent"}


@app.post("/reset-password")
def reset_password(data: ResetPasswordRequest):
    """
    Purpose: Set a new password using a valid reset token.

    jwt.decode()                      — verify token signature and expiry
    payload.get("purpose")            — confirm token was issued for password reset
    jwt.ExpiredSignatureError         — token has passed its 15-min expiry
    jwt.InvalidTokenError             — token is tampered or malformed
    _check_password_history()         — reject if new password matches last 5
    password_hash.hash()              — hash the new plain-text password
    $set                              — update the "password" field in MongoDB
    $push + $each + $slice: -5        — append new hash to history, keep last 5 only
    """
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

    # block if new password was used in the last 5 passwords
    _check_password_history(user, data.new_password)

    new_hash = password_hash.hash(data.new_password)

    users_collection.update_one(
        {"username": username},
        {
            "$set":  {"password": new_hash},
            "$push": {
                "password_history": {
                    "$each":  [new_hash],   # add new hash to the array
                    "$slice": -5            # keep only the last 5 entries
                }
            }
        }
    )
    return {"message": "Password reset successfully"}


# ============================================================
# CHANGE PASSWORD ENDPOINT  (protected — requires JWT)
# ============================================================

@app.post("/change-password")
def change_password(data: ChangePasswordRequest, username: str = Depends(verify_token)):
    """
    Purpose: Let a logged-in user change their own password.

    verify_token (Depends)                 — confirms the user is logged in
    password_hash.verify(current, stored)  — confirm they know their current password
    _check_password_history()              — block reuse of last 5 passwords
    password_hash.hash(new_plain)          — hash the new password before storing
    $set + $push + $slice: -5             — save new hash and update history array
    """
    user = users_collection.find_one({"username": username})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # verify they know their current password before allowing the change
    if not password_hash.verify(data.current_password, user["password"]):
        raise HTTPException(status_code=401, detail="Current password is incorrect")

    # block if new password matches any of the last 5
    _check_password_history(user, data.new_password)

    new_hash = password_hash.hash(data.new_password)

    users_collection.update_one(
        {"username": username},
        {
            "$set":  {"password": new_hash},
            "$push": {
                "password_history": {
                    "$each":  [new_hash],   # add new hash to the array
                    "$slice": -5            # keep only the last 5 entries
                }
            }
        }
    )
    return {"message": "Password changed successfully"}
