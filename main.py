import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from database import client, users_collection, students_collection
from routers import auth, users, students

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # STARTUP — create indexes once when the app starts
    try:
        users_collection.create_index("username",    unique=True)
        students_collection.create_index("student_id", unique=True)
        print("✓ MongoDB connected and indexes ready")
    except Exception as e:
        print(f"⚠ MongoDB connection failed at startup: {e}")
    yield
    # SHUTDOWN — close the MongoDB connection pool
    client.close()


app = FastAPI(
    title="Student Management API",
    description="FastAPI + MongoDB Atlas with JWT authentication",
    version="1.0.0",
    lifespan=lifespan
)

# CORS — allow frontend on EC2 or localhost to call this API
cors_origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Wire routers — each router owns its own prefix and routes
app.include_router(auth.router)       # /auth/register, /auth/login, etc.
app.include_router(users.router)      # /users, /users/{username}
app.include_router(students.router)   # /students, /students/{id}


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "running", "time": datetime.now(timezone.utc).isoformat()}
