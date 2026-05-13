import os
from pymongo import MongoClient
from pymongo.collection import Collection

_client = None
_db = None


def get_db():
    global _client, _db
    if _db is None:
        uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
        db_name = os.getenv("MONGO_DB", "imoveis")
        _client = MongoClient(uri)
        _db = _client[db_name]
    return _db


def get_properties_collection() -> Collection:
    return get_db()["properties"]
