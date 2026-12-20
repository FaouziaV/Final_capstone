from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
import random
from exception.project_exceptions import (
    ValidationError, RuleViolationError, RecordNotFoundError,
    TechnicianUnavailableError, DuplicateRecordError,
)


class SmartBuildingService(ABC):
    @abstractmethod
    def register_building(self, name, address, performed_by="Facility Manager"): ...
    @abstractmethod
    def register_zone(self, building_id, name, area_sq_m, performed_by="Facility Manager"): ...
    @abstractmethod
    def register_device(self, zone_id, code, device_type, performed_by="Facility Manager"): ...
    @abstractmethod
    def add_reading(self, device_id, value, unit, performed_by="Simulator"): ...
    @abstractmethod
    def create_threshold_rule(self, name, metric, min_value, max_value, device_ids, performed_by="Facility Manager"): ...
    @abstractmethod
    def create_work_order(self, device_id, description, performed_by="Facility Manager"): ...
    @abstractmethod
    def assign_work_order(self, work_order_id, technician_id, performed_by="Facility Manager"): ...
    @abstractmethod
    def close_work_order(self, work_order_id, performed_by="Technician"): ...


class SmartBuildingServiceImpl(SmartBuildingService):
    """SQL Server business layer. MongoDB logging is called only after SQL commits."""
    def __init__(self, connection, activity_log):
        self.connection = connection
        self.activity_log = activity_log

    @staticmethod
    def _required(value, label):
        if value is None or not str(value).strip():
            raise ValidationError(f"{label} cannot be empty")
        return str(value).strip()

    @staticmethod
    def _decimal(value, label):
        try:
            result = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise ValidationError(f"{label} must be a valid number")
        if not result.is_finite():
            raise ValidationError(f"{label} must be finite")
        return result

    def _execute_insert(self, sql, params):
        cursor = self.connection.cursor()
        cursor.execute(sql, params)
        row = cursor.fetchone()
        self.connection.commit()
        return int(row[0])

    def _log(self, operation, record_id, performed_by, details):
        try:
            self.activity_log.log(operation, record_id, performed_by, details)
        except Exception as exc:
            print(f"WARNING: SQL operation succeeded but MongoDB logging failed: {exc}")

    def register_building(self, name, address, performed_by="Facility Manager"):
        name = self._required(name, "Building name")
        address = self._required(address, "Address")
        try:
            record_id = self._execute_insert(
                "INSERT INTO Building(BuildingName, Address) OUTPUT INSERTED.BuildingID VALUES (?, ?)",
                (name, address))
        except Exception as exc:
            self.connection.rollback()
            raise DuplicateRecordError(f"Could not register building: {exc}")
        self._log("REGISTER_BUILDING", record_id, performed_by, {"name": name})
        return record_id

    def register_zone(self, building_id, name, area_sq_m, performed_by="Facility Manager"):
        name = self._required(name, "Zone name")
        area = self._decimal(area_sq_m, "Area")
        if area <= 0:
            raise ValidationError("Area must be greater than zero")
        self._ensure_exists("Building", "BuildingID", building_id)
        record_id = self._execute_insert(
            "INSERT INTO Zone(BuildingID, ZoneName, AreaSqM) OUTPUT INSERTED.ZoneID VALUES (?, ?, ?)",
            (building_id, name, area))
        self._log("REGISTER_ZONE", record_id, performed_by, {"building_id": building_id, "name": name})
        return record_id

    def register_device(self, zone_id, code, device_type, performed_by="Facility Manager"):
        code = self._required(code, "Device code")
        device_type = self._required(device_type, "Device type").upper()
        if device_type not in ("POWER", "TEMPERATURE", "OCCUPANCY"):
            raise ValidationError("Device type must be POWER, TEMPERATURE or OCCUPANCY")
        self._ensure_exists("Zone", "ZoneID", zone_id)
        record_id = self._execute_insert(
            "INSERT INTO Device(ZoneID, DeviceCode, DeviceType, Status, LastSeen) "
            "OUTPUT INSERTED.DeviceID VALUES (?, ?, ?, 'Online', GETDATE())",
            (zone_id, code, device_type))
        self._log("REGISTER_DEVICE", record_id, performed_by, {"zone_id": zone_id, "code": code})
        return record_id

    def create_threshold_rule(self, name, metric, min_value, max_value, device_ids, performed_by="Facility Manager"):
        name = self._required(name, "Rule name")
        metric = self._required(metric, "Metric").upper()
        low = self._decimal(min_value, "Minimum") if min_value not in (None, "") else None
        high = self._decimal(max_value, "Maximum") if max_value not in (None, "") else None
        if low is None and high is None:
            raise ValidationError("At least one threshold boundary is required")
        if low is not None and high is not None and low >= high:
            raise ValidationError("Minimum must be lower than maximum")
        if not device_ids:
            raise ValidationError("Select at least one device")
        cursor = self.connection.cursor()
        try:
            cursor.execute("INSERT INTO ThresholdRule(RuleName, Metric, MinValue, MaxValue) "
                           "OUTPUT INSERTED.RuleID VALUES (?, ?, ?, ?)", (name, metric, low, high))
            rule_id = int(cursor.fetchone()[0])
            for device_id in device_ids:
                cursor.execute("SELECT 1 FROM Device WHERE DeviceID=?", (device_id,))
                if cursor.fetchone() is None:
                    raise RecordNotFoundError(f"Device {device_id} not found")
                cursor.execute("INSERT INTO DeviceThresholdRule(DeviceID, RuleID) VALUES (?, ?)",
                               (device_id, rule_id))
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise
        self._log("CREATE_THRESHOLD_RULE", rule_id, performed_by, {"devices": list(device_ids), "metric": metric})
        return rule_id

    def add_reading(self, device_id, value, unit, performed_by="Simulator"):
        number = self._decimal(value, "Reading")
        unit = self._required(unit, "Unit")
        cursor = self.connection.cursor()
        cursor.execute("SELECT DeviceType, Status FROM Device WHERE DeviceID=?", (device_id,))
        device = cursor.fetchone()
        if device is None:
            raise RecordNotFoundError(f"Device {device_id} not found")
        device_type, status = device[0], device[1]
        limits = {"TEMPERATURE": (Decimal("-50"), Decimal("100")),
                  "POWER": (Decimal("0"), Decimal("100000")),
                  "OCCUPANCY": (Decimal("0"), Decimal("10000"))}
        low, high = limits.get(device_type, (Decimal("0"), Decimal("100000")))
        if number < low or number > high:
            raise RuleViolationError(f"{device_type} reading must be between {low} and {high}")
        cursor.execute("INSERT INTO Reading(DeviceID, ReadingValue, Unit, RecordedAt) "
                       "OUTPUT INSERTED.ReadingID VALUES (?, ?, ?, GETDATE())", (device_id, number, unit))
        reading_id = int(cursor.fetchone()[0])
        cursor.execute("UPDATE Device SET LastSeen=GETDATE(), Status='Online' WHERE DeviceID=?", (device_id,))
        cursor.execute("SELECT r.RuleID, r.RuleName, r.MinValue, r.MaxValue FROM ThresholdRule r "
                       "JOIN DeviceThresholdRule x ON x.RuleID=r.RuleID WHERE x.DeviceID=? AND r.Metric=?",
                       (device_id, device_type))
        for rule_id, rule_name, min_value, max_value in cursor.fetchall():
            breach = (min_value is not None and number < Decimal(str(min_value))) or \
                     (max_value is not None and number > Decimal(str(max_value)))
            if breach:
                cursor.execute("SELECT TOP 1 AlertID FROM Alert WHERE DeviceID=? AND RuleID=? "
                               "AND CreatedAt >= DATEADD(MINUTE,-5,GETDATE()) ORDER BY CreatedAt DESC",
                               (device_id, rule_id))
                if cursor.fetchone() is None:  
                    cursor.execute("INSERT INTO Alert(DeviceID, RuleID, ReadingID, Message, Status, CreatedAt) "
                                   "VALUES (?, ?, ?, ?, 'Open', GETDATE())",
                                   (device_id, rule_id, reading_id, f"{rule_name} breached: {number} {unit}"))
        self.connection.commit()
        self._log("ADD_READING", reading_id, performed_by, {"device_id": device_id, "value": str(number), "unit": unit})
        return reading_id

    def simulate_readings(self, count=5, performed_by="Simulator"):
        if count < 1 or count > 100:
            raise ValidationError("Simulation count must be between 1 and 100")
        cursor = self.connection.cursor()
        cursor.execute("SELECT DeviceID, DeviceType FROM Device WHERE Status='Online'")
        devices = cursor.fetchall()
        if not devices:
            raise RuleViolationError("No online devices are registered")
        created = []
        for _ in range(count):
            device_id, device_type = random.choice(devices)
            if device_type == "TEMPERATURE":
                value, unit = round(random.uniform(18, 42), 2), "C"
            elif device_type == "POWER":
                value, unit = round(random.uniform(0.5, 15), 2), "kWh"
            else:
                value, unit = random.randint(0, 80), "persons"
            created.append(self.add_reading(device_id, value, unit, performed_by))
        return created

    def create_work_order(self, device_id, description, performed_by="Facility Manager"):
        description = self._required(description, "Description")
        self._ensure_exists("Device", "DeviceID", device_id)
        record_id = self._execute_insert(
            "INSERT INTO WorkOrder(DeviceID, Description, Status, CreatedAt) "
            "OUTPUT INSERTED.WorkOrderID VALUES (?, ?, 'Open', GETDATE())", (device_id, description))
        self._log("CREATE_WORK_ORDER", record_id, performed_by, {"device_id": device_id})
        return record_id

    def assign_work_order(self, work_order_id, technician_id, performed_by="Facility Manager"):
        cursor = self.connection.cursor()
        cursor.execute("SELECT Status FROM WorkOrder WHERE WorkOrderID=?", (work_order_id,))
        order = cursor.fetchone()
        if order is None:
            raise RecordNotFoundError(f"Work order {work_order_id} not found")
        if order[0] != "Open":
            raise RuleViolationError("Only Open work orders can be assigned")
        cursor.execute("SELECT Availability FROM Technician WHERE TechnicianID=?", (technician_id,))
        technician = cursor.fetchone()
        if technician is None:
            raise RecordNotFoundError(f"Technician {technician_id} not found")
        if technician[0] != "Available":  # BR4
            raise TechnicianUnavailableError("Work order can only be assigned to an available technician")
        try:
            cursor.execute("UPDATE WorkOrder SET TechnicianID=?, Status='Assigned', AssignedAt=GETDATE() WHERE WorkOrderID=?",
                           (technician_id, work_order_id))
            cursor.execute("UPDATE Technician SET Availability='Busy' WHERE TechnicianID=?", (technician_id,))
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise
        self._log("ASSIGN_WORK_ORDER", work_order_id, performed_by, {"technician_id": technician_id})

    def close_work_order(self, work_order_id, performed_by="Technician"):
        cursor = self.connection.cursor()
        cursor.execute("SELECT TechnicianID, Status FROM WorkOrder WHERE WorkOrderID=?", (work_order_id,))
        row = cursor.fetchone()
        if row is None:
            raise RecordNotFoundError(f"Work order {work_order_id} not found")
        technician_id, status = row
        if status != "Assigned":
            raise RuleViolationError("Only Assigned work orders can be closed")
        cursor.execute("UPDATE WorkOrder SET Status='Closed', ClosedAt=GETDATE() WHERE WorkOrderID=?", (work_order_id,))
        if technician_id is not None:
            cursor.execute("UPDATE Technician SET Availability='Available' WHERE TechnicianID=?", (technician_id,))
        self.connection.commit()
        self._log("CLOSE_WORK_ORDER", work_order_id, performed_by, {})

    def mark_offline_devices(self, performed_by="System"):
        cursor = self.connection.cursor()
        cursor.execute("UPDATE Device SET Status='Offline' OUTPUT INSERTED.DeviceID "
                       "WHERE Status='Online' AND LastSeen < DATEADD(MINUTE,-30,GETDATE())")
        ids = [int(row[0]) for row in cursor.fetchall()]
        self.connection.commit()
        for device_id in ids:
            self._log("MARK_DEVICE_OFFLINE", device_id, performed_by, {})
        return ids

    def calculate_zone_energy_cost(self, zone_id, start, end):
        self._ensure_exists("Zone", "ZoneID", zone_id)
        if end <= start:
            raise ValidationError("End date must be later than start date")
        cursor = self.connection.cursor()
        cursor.execute("SELECT COALESCE(SUM(CAST(r.ReadingValue AS DECIMAL(18,4))),0) "
                       "FROM Reading r JOIN Device d ON d.DeviceID=r.DeviceID "
                       "WHERE d.ZoneID=? AND d.DeviceType='POWER' AND r.RecordedAt>=? AND r.RecordedAt<?",
                       (zone_id, start, end))
        energy = Decimal(str(cursor.fetchone()[0]))
        # Two-slab tariff: first 100 kWh at 5.00, remaining units at 8.00.
        first_slab = min(energy, Decimal("100"))
        second_slab = max(energy - Decimal("100"), Decimal("0"))
        cost = first_slab * Decimal("5.00") + second_slab * Decimal("8.00")
        return {"zone_id": zone_id, "energy_kwh": energy, "cost": cost}

    def _ensure_exists(self, table, key, record_id):
        cursor = self.connection.cursor()
        cursor.execute(f"SELECT 1 FROM {table} WHERE {key}=?", (record_id,))
        if cursor.fetchone() is None:
            raise RecordNotFoundError(f"{table} record {record_id} not found")

    def list_rows(self, sql, params=()):
        cursor = self.connection.cursor()
        cursor.execute(sql, params)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def report_energy_per_zone_day(self, report_date):
        return self.list_rows("SELECT * FROM vw_EnergyPerZoneDay WHERE ReadingDate=? ORDER BY BuildingName, ZoneName", (report_date,))

    def report_offline_devices(self):
        return self.list_rows("SELECT d.DeviceID,d.DeviceCode,d.DeviceType,d.LastSeen,z.ZoneName,b.BuildingName "
                              "FROM Device d JOIN Zone z ON z.ZoneID=d.ZoneID JOIN Building b ON b.BuildingID=z.BuildingID "
                              "WHERE d.Status='Offline' ORDER BY d.LastSeen")

    def report_work_orders_by_status(self):
        return self.list_rows("SELECT Status, COUNT(*) AS WorkOrderCount FROM WorkOrder GROUP BY Status ORDER BY Status")

    def list_buildings(self):
        return self.list_rows("SELECT * FROM Building ORDER BY BuildingID")
    def list_zones(self):
        return self.list_rows("SELECT z.*,b.BuildingName FROM Zone z JOIN Building b ON b.BuildingID=z.BuildingID ORDER BY z.ZoneID")
    def list_devices(self):
        return self.list_rows("SELECT d.*,z.ZoneName FROM Device d JOIN Zone z ON z.ZoneID=d.ZoneID ORDER BY d.DeviceID")
    def list_technicians(self):
        return self.list_rows("SELECT * FROM Technician ORDER BY TechnicianID")
    def list_work_orders(self):
        return self.list_rows("SELECT * FROM WorkOrder ORDER BY WorkOrderID DESC")

    def get_dashboard_data(self):
        """Return the live operational metrics used by the console dashboard."""
        summary = self.list_rows("""
            SELECT
                (SELECT COUNT(*) FROM Building) AS BuildingCount,
                (SELECT COUNT(*) FROM Zone) AS ZoneCount,
                (SELECT COUNT(*) FROM Device) AS DeviceCount,
                (SELECT COUNT(*) FROM Device WHERE Status='Online') AS OnlineDevices,
                (SELECT COUNT(*) FROM Device WHERE Status='Offline') AS OfflineDevices,
                (SELECT COUNT(*) FROM Alert WHERE Status='Open') AS OpenAlerts,
                (SELECT COUNT(*) FROM Alert WHERE Status='Acknowledged') AS AcknowledgedAlerts,
                (SELECT COUNT(*) FROM Alert WHERE Status='Resolved') AS ResolvedAlerts,
                (SELECT COUNT(*) FROM WorkOrder WHERE Status='Open') AS OpenWorkOrders,
                (SELECT COUNT(*) FROM WorkOrder WHERE Status='Assigned') AS AssignedWorkOrders,
                (SELECT COUNT(*) FROM WorkOrder WHERE Status='Closed') AS ClosedWorkOrders,
                (SELECT COUNT(*) FROM Technician WHERE Availability='Available') AS AvailableTechnicians,
                (SELECT COUNT(*) FROM Technician WHERE Availability='Busy') AS BusyTechnicians,
                (SELECT COALESCE(SUM(r.ReadingValue), 0)
                   FROM Reading r JOIN Device d ON d.DeviceID=r.DeviceID
                  WHERE d.DeviceType='POWER' AND CAST(r.RecordedAt AS DATE)=CAST(GETDATE() AS DATE)) AS TodayEnergyKWh
        """)
        today_cost = self.list_rows("""
            WITH ZoneEnergy AS (
                SELECT d.ZoneID, SUM(r.ReadingValue) AS EnergyKWh
                  FROM Reading r JOIN Device d ON d.DeviceID=r.DeviceID
                 WHERE d.DeviceType='POWER' AND CAST(r.RecordedAt AS DATE)=CAST(GETDATE() AS DATE)
                 GROUP BY d.ZoneID
            )
            SELECT COALESCE(SUM(CASE WHEN EnergyKWh <= 100 THEN EnergyKWh * 5.00
                                     ELSE 100 * 5.00 + (EnergyKWh - 100) * 8.00 END), 0) AS TodayEnergyCost
              FROM ZoneEnergy
        """)
        latest_alerts = self.list_rows("""
            SELECT TOP 5 a.AlertID, a.Message, a.Status, a.CreatedAt,
                   d.DeviceCode, z.ZoneName, b.BuildingName
              FROM Alert a
              JOIN Device d ON d.DeviceID=a.DeviceID
              JOIN Zone z ON z.ZoneID=d.ZoneID
              JOIN Building b ON b.BuildingID=z.BuildingID
             WHERE a.Status='Open'
             ORDER BY a.CreatedAt DESC
        """)
        pending_work_orders = self.list_rows("""
            SELECT TOP 5 w.WorkOrderID, w.Description, w.Status,
                   d.DeviceCode, t.TechnicianName
              FROM WorkOrder w
              JOIN Device d ON d.DeviceID=w.DeviceID
              LEFT JOIN Technician t ON t.TechnicianID=w.TechnicianID
             WHERE w.Status IN ('Open','Assigned')
             ORDER BY w.CreatedAt DESC
        """)
        recent_readings = self.list_rows("""
            SELECT TOP 5 r.ReadingID, d.DeviceCode, d.DeviceType,
                   r.ReadingValue, r.Unit, r.RecordedAt
              FROM Reading r JOIN Device d ON d.DeviceID=r.DeviceID
             ORDER BY r.RecordedAt DESC
        """)
        technicians = self.list_rows("""
            SELECT TechnicianID, TechnicianName, Availability
              FROM Technician
             ORDER BY CASE Availability WHEN 'Available' THEN 0 ELSE 1 END, TechnicianName
        """)
        data = summary[0] if summary else {}
        data['TodayEnergyCost'] = today_cost[0].get('TodayEnergyCost', 0) if today_cost else 0
        data['LatestAlerts'] = latest_alerts
        data['PendingWorkOrders'] = pending_work_orders
        data['RecentReadings'] = recent_readings
        data['Technicians'] = technicians
        return data
