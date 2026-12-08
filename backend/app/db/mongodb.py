
from pymongo import MongoClient
from pymongo.server_api import ServerApi

from app.core.config import settings


client = MongoClient(
    settings.MONGODB_URL,
    server_api=ServerApi("1"),
    serverSelectionTimeoutMS=10000
)

mongodb = client["nyaydesk"]


def get_mongodb():
    return mongodb


def test_mongodb_connection():
    try:
        client.admin.command("ping")
        print("MongoDB Atlas connected successfully!")
        return True
    except Exception as e:
        print(f"MongoDB connection failed: {e}")
        return False
