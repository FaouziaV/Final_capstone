
import unittest
from dao.smart_building_service import SmartBuildingServiceImpl
from exception.project_exceptions import (
    RecordNotFoundError,
    RuleViolationError,
    TechnicianUnavailableError,
)


class ScriptedCursor:
    """A small cursor fake that returns one scripted result per execute call."""
    def __init__(self, responses):
        self.responses = list(responses)
        self.current = None
        self.queries = []
        self.description = []

    def execute(self, sql, params=()):
        self.queries.append((sql, params))
        self.current = self.responses.pop(0) if self.responses else None
        return self

    def fetchone(self):
        if isinstance(self.current, list):
            return self.current[0] if self.current else None
        return self.current

    def fetchall(self):
        if self.current is None:
            return []
        if isinstance(self.current, list):
            return self.current
        return [self.current]


class ScriptedConnection:
    def __init__(self, responses):
        self.fake_cursor = ScriptedCursor(responses)
        self.commits = 0
        self.rollbacks = 0

    def cursor(self):
        return self.fake_cursor

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


class FakeActivityLog:
    def __init__(self):
        self.entries = []

    def log(self, *args):
        self.entries.append(args)


class BusinessWorkflowTests(unittest.TestCase):
    def make_service(self, responses):
        self.connection = ScriptedConnection(responses)
        self.activity_log = FakeActivityLog()
        return SmartBuildingServiceImpl(self.connection, self.activity_log)

    def test_br1_rejects_impossible_temperature_before_insert(self):
        service = self.make_service([("TEMPERATURE", "Online")])

        with self.assertRaises(RuleViolationError):
            service.add_reading(2, 900, "C")

        self.assertEqual(self.connection.commits, 0)
        self.assertEqual(len(self.connection.fake_cursor.queries), 1)
        self.assertEqual(self.activity_log.entries, [])

    def test_br1_accepts_valid_temperature_and_saves_reading(self):
        service = self.make_service([
            ("TEMPERATURE", "Online"),  # device lookup
            (120,),                      # inserted ReadingID
            None,                        # update LastSeen
            [],                          # no matching threshold rules
        ])

        reading_id = service.add_reading(2, 28, "C")

        self.assertEqual(reading_id, 120)
        self.assertEqual(self.connection.commits, 1)
        self.assertEqual(self.activity_log.entries[0][0], "ADD_READING")
        self.assertEqual(self.activity_log.entries[0][1], 120)

    def test_br1_rejects_reading_for_unknown_device(self):
        service = self.make_service([None])

        with self.assertRaises(RecordNotFoundError):
            service.add_reading(999, 25, "C")

        self.assertEqual(self.connection.commits, 0)
        self.assertEqual(self.activity_log.entries, [])

    def test_br3_suppresses_duplicate_alert_within_five_minutes(self):
        service = self.make_service([
            ("POWER", "Online"),
            (121,),
            None,
            [(7, "High Power", None, 100)],
            (55,),  # an alert already exists in the five-minute window
        ])

        service.add_reading(1, 150, "kWh")

        sql_statements = [query for query, _ in self.connection.fake_cursor.queries]
        self.assertFalse(any("INSERT INTO Alert" in sql for sql in sql_statements))
        self.assertEqual(self.connection.commits, 1)
        self.assertEqual(self.activity_log.entries[0][0], "ADD_READING")

    def test_threshold_breach_creates_alert_when_no_recent_alert_exists(self):
        service = self.make_service([
            ("POWER", "Online"),
            (122,),
            None,
            [(7, "High Power", None, 100)],
            None,  # no recent alert
            None,  # alert insert
        ])

        service.add_reading(1, 150, "kWh")

        sql_statements = [query for query, _ in self.connection.fake_cursor.queries]
        self.assertTrue(any("INSERT INTO Alert" in sql for sql in sql_statements))
        self.assertEqual(self.connection.commits, 1)

    def test_br2_marks_stale_devices_offline_and_logs_each_device(self):
        service = self.make_service([[(6,), (8,)]])

        offline_ids = service.mark_offline_devices()

        self.assertEqual(offline_ids, [6, 8])
        self.assertEqual(self.connection.commits, 1)
        self.assertEqual([entry[0] for entry in self.activity_log.entries],
                         ["MARK_DEVICE_OFFLINE", "MARK_DEVICE_OFFLINE"])
        self.assertEqual([entry[1] for entry in self.activity_log.entries], [6, 8])

    def test_br4_rejects_assignment_to_busy_technician(self):
        service = self.make_service([("Open",), ("Busy",)])

        with self.assertRaises(TechnicianUnavailableError):
            service.assign_work_order(5, 1)

        self.assertEqual(self.connection.commits, 0)
        self.assertEqual(self.activity_log.entries, [])

    def test_br4_assigns_open_work_order_to_available_technician(self):
        service = self.make_service([("Open",), ("Available",), None, None])

        service.assign_work_order(5, 2)

        self.assertEqual(self.connection.commits, 1)
        self.assertEqual(self.activity_log.entries[0][0], "ASSIGN_WORK_ORDER")
        self.assertEqual(self.activity_log.entries[0][1], 5)
        self.assertEqual(self.activity_log.entries[0][3], {"technician_id": 2})

    def test_work_order_cannot_be_assigned_twice(self):
        service = self.make_service([("Assigned",)])

        with self.assertRaises(RuleViolationError):
            service.assign_work_order(5, 2)

        self.assertEqual(self.connection.commits, 0)

    def test_closing_work_order_releases_technician(self):
        service = self.make_service([(2, "Assigned"), None, None])

        service.close_work_order(5)

        self.assertEqual(self.connection.commits, 1)
        sql_statements = [query for query, _ in self.connection.fake_cursor.queries]
        self.assertTrue(any("UPDATE WorkOrder SET Status='Closed'" in sql
                            for sql in sql_statements))
        self.assertTrue(any("UPDATE Technician SET Availability='Available'" in sql
                            for sql in sql_statements))
        self.assertEqual(self.activity_log.entries[0][0], "CLOSE_WORK_ORDER")

    def test_only_assigned_work_orders_can_be_closed(self):
        service = self.make_service([(None, "Open")])

        with self.assertRaises(RuleViolationError):
            service.close_work_order(5)

        self.assertEqual(self.connection.commits, 0)
        self.assertEqual(self.activity_log.entries, [])


if __name__ == "__main__":
    unittest.main()
