"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                     FASTAPI COMPLETE CHEAT SHEET                            ║
╚══════════════════════════════════════════════════════════════════════════════╝

IMPORT REFERENCE
─────────────────────────────────────────────────────────────────────────────
from fastapi import FastAPI               → creates the app instance
from fastapi import HTTPException         → raises HTTP error responses
from fastapi import Depends               → injects shared logic into routes
from fastapi import Request               → access raw HTTP request object
from fastapi import Response              → build custom HTTP responses
from fastapi import status                → HTTP status code constants
from fastapi import Form                  → read HTML form data
from fastapi import File, UploadFile      → handle file uploads
from fastapi import BackgroundTasks       → run tasks after sending response
from fastapi import APIRouter             → group routes into separate files
from fastapi import Query                 → validate query parameters
from fastapi import Path                  → validate path parameters
from fastapi import Body                  → validate request body fields
from fastapi import Header                → read HTTP request headers
from fastapi import Cookie                → read HTTP cookies
from fastapi.middleware.cors import CORSMiddleware  → allow cross-origin requests
from fastapi.security import HTTPBearer   → extract Bearer token from header
from fastapi.security import OAuth2PasswordBearer   → OAuth2 token scheme
from fastapi.responses import JSONResponse          → return JSON manually
from fastapi.responses import HTMLResponse          → return HTML content
from fastapi.responses import RedirectResponse      → redirect to another URL
from fastapi.responses import FileResponse          → return a file download
from fastapi.staticfiles import StaticFiles         → serve static files (CSS, JS)
from fastapi.templating import Jinja2Templates      → render HTML templates
from bson import ObjectId                           → MongoDB ObjectId type for _id queries
from pymongo import MongoClient, ASCENDING, DESCENDING  → DB client + sort constants


╔══════════════════════════════════════════════════════════════════════════════╗
║  1. APP INSTANCE                                                             ║
╚══════════════════════════════════════════════════════════════════════════════╝

app = FastAPI()
  → Creates the ASGI web application. All routes and middleware attach to this.

app = FastAPI(
    title        = "My API",          # shown in /docs
    description  = "API description", # shown in /docs
    version      = "1.0.0",           # API version label
    docs_url     = "/docs",           # Swagger UI path  (set None to disable)
    redoc_url    = "/redoc",          # ReDoc UI path    (set None to disable)
    lifespan     = lifespan_fn        # startup/shutdown handler
)


╔══════════════════════════════════════════════════════════════════════════════╗
║  2. HTTP METHOD DECORATORS (ROUTES)                                          ║
╚══════════════════════════════════════════════════════════════════════════════╝

@app.get("/path")        → GET    — read / fetch data
@app.post("/path")       → POST   — create a new resource
@app.put("/path")        → PUT    — fully replace a resource
@app.patch("/path")      → PATCH  — partially update a resource
@app.delete("/path")     → DELETE — remove a resource
@app.options("/path")    → OPTIONS — CORS preflight
@app.head("/path")       → HEAD   — like GET but no body (check headers only)

ROUTE PARAMETERS:
  status_code  = 201     → HTTP status code returned on success
  tags         = ["Users"]   → group endpoints in /docs
  summary      = "..."   → short description shown in /docs
  description  = "..."   → longer description shown in /docs
  response_model = User  → defines the shape of the response (auto-validated)
  deprecated   = True    → marks endpoint as deprecated in /docs


╔══════════════════════════════════════════════════════════════════════════════╗
║  3. PATH & QUERY PARAMETERS                                                  ║
╚══════════════════════════════════════════════════════════════════════════════╝

PATH PARAMETER — part of the URL path:
  @app.get("/users/{user_id}")
  def get_user(user_id: int):          # /users/42  → user_id = 42

QUERY PARAMETER — after the ? in the URL:
  @app.get("/students")
  def get_students(skip: int = 0, limit: int = 10):
      pass                             # /students?skip=0&limit=10

QUERY WITH VALIDATION:
  from fastapi import Query
  def search(q: str = Query(min_length=3, max_length=50)):
      pass

PATH WITH VALIDATION:
  from fastapi import Path
  def get_item(item_id: int = Path(ge=1, le=1000)):  # 1 ≤ id ≤ 1000
      pass


╔══════════════════════════════════════════════════════════════════════════════╗
║  4. REQUEST BODY (Pydantic Models)                                           ║
╚══════════════════════════════════════════════════════════════════════════════╝

from pydantic import BaseModel, Field

class Item(BaseModel):
    name:  str           = Field(..., min_length=1)   # required
    price: float         = Field(..., gt=0)            # must be > 0
    stock: int           = Field(0, ge=0)              # optional, default 0

@app.post("/items")
def create_item(item: Item):       # FastAPI reads JSON body → Item object
    return item.model_dump()       # converts back to dict

FIELD VALIDATORS:
  ...              → required (no default)
  default value   → optional
  min_length       → minimum string length
  max_length       → maximum string length
  gt / ge          → greater than / greater than or equal (numbers)
  lt / le          → less than / less than or equal (numbers)
  pattern          → regex pattern for strings
  description      → shown in /docs


╔══════════════════════════════════════════════════════════════════════════════╗
║  5. HTTPException — RETURNING ERRORS                                         ║
╚══════════════════════════════════════════════════════════════════════════════╝

raise HTTPException(status_code=404, detail="Not found")

COMMON STATUS CODES:
  200  → OK (default success)
  201  → Created (new resource made)
  204  → No Content (success, nothing to return)
  400  → Bad Request (client sent wrong data)
  401  → Unauthorized (not logged in / bad token)
  403  → Forbidden (logged in but no permission)
  404  → Not Found (resource doesn't exist)
  409  → Conflict (duplicate, e.g. username taken)
  422  → Unprocessable Entity (validation failed — auto by FastAPI)
  500  → Internal Server Error

USING status CONSTANTS (instead of magic numbers):
  from fastapi import status
  raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="...")


╔══════════════════════════════════════════════════════════════════════════════╗
║  6. DEPENDS — DEPENDENCY INJECTION                                           ║
╚══════════════════════════════════════════════════════════════════════════════╝

Purpose: Share logic between routes without repeating code.
         FastAPI calls the dependency function and injects the result.

def get_db():
    return db_connection

@app.get("/users")
def get_users(db = Depends(get_db)):   # db is injected automatically
    pass

COMMON USES:
  Depends(verify_token)   → protect a route (JWT authentication)
  Depends(get_db)         → inject a database session
  Depends(get_settings)   → inject config/settings
  Depends(pagination)     → reuse skip/limit params across routes


╔══════════════════════════════════════════════════════════════════════════════╗
║  7. SECURITY                                                                 ║
╚══════════════════════════════════════════════════════════════════════════════╝

from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()
  → Reads "Authorization: Bearer <token>" from the request header

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials   # the raw token string
    # decode and validate the token here

PROTECT A ROUTE:
  @app.get("/protected")
  def protected_route(username: str = Depends(verify_token)):
      return {"user": username}


╔══════════════════════════════════════════════════════════════════════════════╗
║  8. LIFESPAN — STARTUP & SHUTDOWN                                            ║
╚══════════════════════════════════════════════════════════════════════════════╝

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- STARTUP: runs once before the app accepts requests ---
    print("App starting...")
    yield
    # --- SHUTDOWN: runs once after the app stops ---
    print("App shutting down...")

app = FastAPI(lifespan=lifespan)


╔══════════════════════════════════════════════════════════════════════════════╗
║  9. MIDDLEWARE                                                               ║
╚══════════════════════════════════════════════════════════════════════════════╝

Purpose: Code that runs on every request before it hits a route.

CORS (allow frontend to call your API from a different domain):
  from fastapi.middleware.cors import CORSMiddleware
  app.add_middleware(
      CORSMiddleware,
      allow_origins     = ["*"],           # or ["http://localhost:3000"]
      allow_credentials = True,
      allow_methods     = ["*"],
      allow_headers     = ["*"],
  )

CUSTOM MIDDLEWARE:
  @app.middleware("http")
  async def log_requests(request: Request, call_next):
      print(f"Request: {request.method} {request.url}")
      response = await call_next(request)   # pass to route
      return response


╔══════════════════════════════════════════════════════════════════════════════╗
║  10. BACKGROUND TASKS                                                        ║
╚══════════════════════════════════════════════════════════════════════════════╝

Purpose: Run slow tasks (send email, write log) AFTER sending the response.

from fastapi import BackgroundTasks

def send_email(email: str):
    print(f"Sending email to {email}...")  # runs after response is sent

@app.post("/register")
def register(user: User, background_tasks: BackgroundTasks):
    background_tasks.add_task(send_email, user.email)
    return {"message": "Registered"}


╔══════════════════════════════════════════════════════════════════════════════╗
║  11. APIROUTER — SPLIT ROUTES INTO FILES                                     ║
╚══════════════════════════════════════════════════════════════════════════════╝

Purpose: Organise a large API into separate files per resource.

# students_router.py
from fastapi import APIRouter
router = APIRouter(prefix="/students", tags=["Students"])

@router.get("/")
def get_students(): ...

# main.py
from students_router import router as students_router
app.include_router(students_router)


╔══════════════════════════════════════════════════════════════════════════════╗
║  12. FILE UPLOADS                                                            ║
╚══════════════════════════════════════════════════════════════════════════════╝

from fastapi import File, UploadFile

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    contents = await file.read()       # read file bytes
    filename  = file.filename          # original file name
    filetype  = file.content_type      # e.g. "image/png"
    return {"filename": filename}


╔══════════════════════════════════════════════════════════════════════════════╗
║  13. RESPONSE TYPES                                                          ║
╚══════════════════════════════════════════════════════════════════════════════╝

return {"key": "value"}              → auto-converts dict to JSON
return JSONResponse(content={...})   → manual JSON with custom headers
return HTMLResponse(content="<h1>")  → return HTML string
return RedirectResponse(url="/home") → redirect browser to another URL
return FileResponse("report.pdf")    → trigger file download


╔══════════════════════════════════════════════════════════════════════════════╗
║  14. MONGODB ObjectId — QUERYING BY INTERNAL _id                            ║
╚══════════════════════════════════════════════════════════════════════════════╝

PURPOSE:
  MongoDB auto-assigns a unique _id (ObjectId) to every document on insert.
  It is a 24-character hex string e.g. "64a1f3c2b5e1234567890abc".
  To query by _id you must convert the string back to ObjectId type first.

KEYWORDS & FUNCTIONS:
  from bson import ObjectId              → import ObjectId class (included with pymongo)
  ObjectId.is_valid(str)                 → True if str is a valid 24-char hex ObjectId
                                            use BEFORE converting — prevents crash on bad input
  ObjectId(str)                          → converts hex string → ObjectId for MongoDB query
  find_one({"_id": ObjectId(str)})       → query document by its MongoDB internal ID
  format_doc(record)                     → converts _id ObjectId → string "id" for JSON response

VALIDATION RULE:
  Always call ObjectId.is_valid() first.
  Passing an invalid string to ObjectId() raises bson.errors.InvalidId (crash).
  Return 404 early instead of letting it crash.

DIFFERENCE — _id vs custom field:
  {"_id": ObjectId("64a1f...")}    → query by MongoDB's auto-generated internal ID
  {"student_id": "S001"}           → query by your own custom field

PYMONGO QUERY METHODS:
  find_one(filter)                       → returns one matching document or None
  find(filter)                           → returns a cursor (all matching documents)
  find().sort(field, ASCENDING)          → sort results A→Z
  find().sort(field, DESCENDING)         → sort results Z→A
  find().skip(n).limit(n)               → pagination
  count_documents(filter)                → count matching documents
  insert_one(doc)                        → insert one document; adds _id to doc in-place
  update_one(filter, {"$set": ...})      → update first matching document
  find_one_and_update(filter, update, return_document=True)  → update and return new doc
  find_one_and_delete(filter)            → delete and return the deleted doc
  aggregate(pipeline)                    → run multi-stage data transformation

MONGODB UPDATE OPERATORS:
  $set         → set a field to a value
  $push        → append a value to an array field
  $each        → push multiple values at once (used with $push)
  $slice: -n   → keep only last n items in array after push
  $pull        → remove a value from an array
  $inc         → increment a numeric field by a value
  $unset       → remove a field from the document
  $group       → aggregation: group documents by a field
  $sum         → aggregation: count or sum values in a group
  $sort        → aggregation: sort the result set


╔══════════════════════════════════════════════════════════════════════════════╗
║  15. PASSWORD RESET FLOW                                                     ║
╚══════════════════════════════════════════════════════════════════════════════╝

PURPOSE:
  Allow a user who forgot their password to reset it safely using a
  short-lived one-time token sent to their email.

FLOW:
  Step 1  POST /forgot-password  → user submits email
  Step 2  Server generates JWT reset token (15 min expiry)
  Step 3  Token sent to user's email (BackgroundTasks + SMTP)
  Step 4  POST /reset-password   → user submits token + new password
  Step 5  Server verifies token, checks history, saves new hash

KEYWORDS & FUNCTIONS:
  ForgotPasswordRequest         → Pydantic schema: email field
  ResetPasswordRequest          → Pydantic schema: token + new_password fields
  jwt.encode()                  → builds and signs the reset token
  "purpose": "password_reset"   → extra claim to prevent token reuse as login
  timedelta(minutes=15)         → token expires in 15 minutes
  jwt.decode()                  → verifies signature and expiry of the token
  payload.get("purpose")        → reads the purpose claim from the token
  jwt.ExpiredSignatureError     → raised when token has passed its expiry
  jwt.InvalidTokenError         → raised for bad/tampered token
  BackgroundTasks               → send email after returning response
  _check_password_history()     → helper: blocks reuse of last 5 passwords
  users_collection.update_one() → saves the new hashed password to MongoDB
  $set                          → MongoDB: update a field value
  $push + $each + $slice: -5    → MongoDB: add to array, keep last 5 only

SECURITY NOTE:
  Always return 200 on /forgot-password even if email not found.
  Returning 404 would reveal which emails are registered (enumeration attack).


╔══════════════════════════════════════════════════════════════════════════════╗
║  16. PASSWORD HISTORY — BLOCK LAST 5 REUSED PASSWORDS                       ║
╚══════════════════════════════════════════════════════════════════════════════╝

PURPOSE:
  Prevent users from reusing any of their last 5 passwords.
  MongoDB stores a "password_history" array field per user document.

MONGODB DOCUMENT SHAPE:
  password          → string  — current hashed password
  password_history  → array   — list of up to 5 previous hashed passwords

KEYWORDS & FUNCTIONS:
  _check_password_history(user, new_plain)   → loops through history list
  user.get("password_history", [])           → safely read array (default empty list)
  password_hash.verify(plain, old_hash)      → True if passwords match
  raise HTTPException(400)                   → reject if password reused
  password_hash.hash(new_plain)              → hash the new password
  $set                                       → update "password" field in MongoDB
  $push                                      → append new hash to history array
  $each: [new_hash]                          → value(s) to add to the array
  $slice: -5                                 → keep only the last 5 items in array
  ChangePasswordRequest                      → schema: current_password + new_password
  POST /change-password                      → protected route (requires JWT token)
  POST /reset-password                       → public route (uses reset token)

MONGODB OPERATORS REFERENCE:
  $set       → update a field value
  $push      → append a value to an array field
  $each      → push multiple values at once (used with $push)
  $slice     → limit array length after push (negative = keep from end)
  $position  → insert at a specific index in the array

ENDPOINTS SUMMARY:
  POST /forgot-password   → public  — generate reset token from email
  POST /reset-password    → public  — set new password using reset token
  POST /change-password   → protected (JWT) — change password while logged in


╔══════════════════════════════════════════════════════════════════════════════╗
║  QUICK REFERENCE — BUILT-IN URLS                                             ║
╚══════════════════════════════════════════════════════════════════════════════╝

http://127.0.0.1:8000/docs    → Swagger UI (interactive test interface)
http://127.0.0.1:8000/redoc   → ReDoc UI (clean documentation view)
http://127.0.0.1:8000/openapi.json  → raw OpenAPI schema (JSON)


╔══════════════════════════════════════════════════════════════════════════════╗
║  UVICORN COMMANDS                                                            ║
╚══════════════════════════════════════════════════════════════════════════════╝

uvicorn main:app                      → run the app
uvicorn main:app --reload             → auto-restart on file changes (dev)
uvicorn main:app --host 0.0.0.0       → expose to network (not just localhost)
uvicorn main:app --port 8080          → run on a custom port
uvicorn main:app --workers 4          → run with 4 worker processes (production)
"""

print("FastAPI Cheat Sheet loaded — read the docstring at the top of this file.")
