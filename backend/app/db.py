from flask import Flask, current_app
from pymongo import MongoClient
from pymongo.database import Database


def initialize_mongodb(app: Flask) -> None:
    uri = app.config.get("MONGODB_URI")
    database_name = app.config.get("MONGODB_DATABASE")

    if not uri and not database_name:
        return
    if not uri or not database_name:
        raise ValueError("MONGODB_URI and MONGODB_DATABASE must be configured together")

    client = MongoClient(uri, serverSelectionTimeoutMS=app.config.get("MONGODB_SERVER_SELECTION_TIMEOUT_MS", 5000))
    app.extensions["mongo_client"] = client
    app.extensions["mongo_db"] = client[database_name]


def get_database() -> Database:
    database = current_app.extensions.get("mongo_db")
    if database is None:
        raise RuntimeError("MongoDB is not configured")
    return database
