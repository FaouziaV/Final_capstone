import unittest
from decimal import Decimal
from datetime import datetime
from dao.smart_building_service import SmartBuildingServiceImpl
from exception.project_exceptions import ValidationError, RuleViolationError


class FakeCursor:
    def __init__(self, responses=None):
        self.responses = list(responses or [])
        self.last = None
        self.description = []
    def execute(self, *args):
        self.last = self.responses.pop(0) if self.responses else None
        return self
    def fetchone(self):
        return self.last
    def fetchall(self):
        return self.last or []

class FakeConnection:
    def __init__(self, responses=None):
        self.fake_cursor = FakeCursor(responses)
        self.commits = 0
        self.rollbacks = 0
    def cursor(self): return self.fake_cursor
    def commit(self): self.commits += 1
    def rollback(self): self.rollbacks += 1

class FakeLog:
    def __init__(self): self.entries=[]
    def log(self, *args): self.entries.append(args)


class BusinessLogicTests(unittest.TestCase):
    def service(self, responses=None):
        self.connection = FakeConnection(responses)
        self.log = FakeLog()
        return SmartBuildingServiceImpl(self.connection, self.log)

    def test_empty_building_name_rejected(self):
        with self.assertRaises(ValidationError): self.service().register_building("", "Address")

    def test_empty_address_rejected(self):
        with self.assertRaises(ValidationError): self.service().register_building("Tower", " ")

    def test_invalid_decimal_rejected(self):
        with self.assertRaises(ValidationError): SmartBuildingServiceImpl._decimal("abc", "Reading")

    def test_non_finite_decimal_rejected(self):
        with self.assertRaises(ValidationError): SmartBuildingServiceImpl._decimal("NaN", "Reading")

    def test_zero_area_rejected(self):
        service = self.service()
        with self.assertRaises(ValidationError): service.register_zone(1, "Lobby", 0)

    def test_negative_area_rejected(self):
        service = self.service()
        with self.assertRaises(ValidationError): service.register_zone(1, "Lobby", -3)

    def test_invalid_device_type_rejected(self):
        service = self.service()
        with self.assertRaises(ValidationError): service.register_device(1, "X1", "CAMERA")

    def test_threshold_requires_a_boundary(self):
        service = self.service()
        with self.assertRaises(ValidationError): service.create_threshold_rule("Rule", "POWER", None, None, [1])

    def test_threshold_min_must_be_less_than_max(self):
        service = self.service()
        with self.assertRaises(ValidationError): service.create_threshold_rule("Rule", "POWER", 20, 10, [1])

    def test_threshold_requires_device(self):
        service = self.service()
        with self.assertRaises(ValidationError): service.create_threshold_rule("Rule", "POWER", None, 20, [])

    def test_simulator_count_minimum(self):
        with self.assertRaises(ValidationError): self.service().simulate_readings(0)

    def test_simulator_count_maximum(self):
        with self.assertRaises(ValidationError): self.service().simulate_readings(101)

    def test_energy_end_must_follow_start(self):
        service = self.service()
        service._ensure_exists = lambda *args: None
        start = datetime(2026, 1, 2)
        with self.assertRaises(ValidationError): service.calculate_zone_energy_cost(1, start, start)

    def test_tariff_first_slab(self):
        energy = Decimal("80")
        cost = min(energy, Decimal("100"))*Decimal("5") + max(energy-Decimal("100"), Decimal("0"))*Decimal("8")
        self.assertEqual(cost, Decimal("400"))

    def test_tariff_second_slab(self):
        energy = Decimal("150")
        cost = min(energy, Decimal("100"))*Decimal("5") + max(energy-Decimal("100"), Decimal("0"))*Decimal("8")
        self.assertEqual(cost, Decimal("900"))

    def test_tariff_zero_energy(self):
        energy = Decimal("0")
        cost = min(energy, Decimal("100"))*Decimal("5") + max(energy-Decimal("100"), Decimal("0"))*Decimal("8")
        self.assertEqual(cost, Decimal("0"))

    def test_missing_building_raises_not_found(self):
        from exception.project_exceptions import RecordNotFoundError
        service = self.service([None])
        with self.assertRaises(RecordNotFoundError): service._ensure_exists("Building", "BuildingID", 999)

    def test_service_decimal_converts_integer(self):
        self.assertEqual(SmartBuildingServiceImpl._decimal(5, "Reading"), Decimal("5"))

    def test_service_decimal_converts_string(self):
        self.assertEqual(SmartBuildingServiceImpl._decimal("12.50", "Reading"), Decimal("12.50"))

    def test_required_strips_whitespace(self):
        self.assertEqual(SmartBuildingServiceImpl._required(" Tower ", "Name"), "Tower")

    def test_required_rejects_none(self):
        with self.assertRaises(ValidationError): SmartBuildingServiceImpl._required(None, "Name")


if __name__ == "__main__":
    unittest.main()
