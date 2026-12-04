import os
from pymongo import MongoClient, ASCENDING, DESCENDING
from dotenv import load_dotenv

load_dotenv()

# single MongoClient shared across the whole app (connection pooling)
client = MongoClient(os.getenv("MONGODB_URI"))
db     = client["user_database"]

users_collection    = db["users"]
students_collection = db["students"]
