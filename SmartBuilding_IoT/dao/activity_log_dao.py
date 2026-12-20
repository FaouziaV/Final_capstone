from datetime import datetime, timezone
from util.mongo_connection import MongoConnection


class ActivityLogDAO:
    def __init__(self, database=None):
        self.collection = (database or MongoConnection.get_database())["activity_log"]

    def log(self, operation: str, record_id, performed_by: str, details: dict):
        self.collection.insert_one({
            "operation": operation,
            "record_id": str(record_id),
            "performed_by": performed_by,
            "occurred_at": datetime.now(timezone.utc),
            "details": details or {},
        })

    def find_by_record_id(self, record_id):
        return list(self.collection.find({"record_id": str(record_id)}, {"_id": 0}))

    def find_by_date_range(self, start, end):
        return list(self.collection.find(
            {"occurred_at": {"$gte": start, "$lt": end}}, {"_id": 0}
        ).sort("occurred_at", -1))

    def count_by_operation(self):
        pipeline = [{"$group": {"_id": "$operation", "count": {"$sum": 1}}},
                    {"$sort": {"_id": 1}}]
        return list(self.collection.aggregate(pipeline))

    def recent(self, limit=20):
        return list(self.collection.find({}, {"_id": 0}).sort("occurred_at", -1).limit(limit))
