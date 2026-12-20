from pymongo import MongoClient
from util.config_reader import ConfigReader


class MongoConnection:
    _client = None

    @classmethod
    def get_database(cls):
        config = ConfigReader.read()["mongodb"]
        if cls._client is None:
            cls._client = MongoClient(config.get("uri"), serverSelectionTimeoutMS=3000)
        return cls._client[config.get("database")]

    @classmethod
    def close_connection(cls):
        if cls._client is not None:
            cls._client.close()
            cls._client = None
