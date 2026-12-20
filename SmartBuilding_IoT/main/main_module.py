from datetime import date, datetime, time, timedelta
from dao.smart_building_service import SmartBuildingServiceImpl
from dao.activity_log_dao import ActivityLogDAO
from util.db_connection import DBConnection
from util.mongo_connection import MongoConnection
from exception.project_exceptions import SmartBuildingError


class MainModule:
    def __init__(self, service):
        self.service = service

    @staticmethod
    def _print_rows(rows):
        if not rows:
            print("No records found.")
            return
        for row in rows:
            print(" | ".join(f"{key}: {value}" for key, value in row.items()))

    @staticmethod
    def _int(prompt):
        return int(input(prompt).strip())

    @staticmethod
    def _value(data, key):
        value = data.get(key, 0)
        return 0 if value is None else value

    @staticmethod
    def _line(char="-", width=88):
        print(char * width)

    def show_dashboard(self):
        """Display a refreshed, at-a-glance view of building operations."""
        data = self.service.get_dashboard_data()
        now = datetime.now().strftime("%d %b %Y  %I:%M:%S %p")

        print("\n")
        self._line("=", 88)
        print("                         SMART BUILDING | OPERATIONS DASHBOARD")
        print(f"                                      {now}")
        self._line("=", 88)

        print("\n  BUILDING OVERVIEW")
        print("  " + "+----------------------+" * 4)
        print("  | Buildings: {:<9} | Zones: {:<12} | Devices: {:<11} | Online: {:<10} |".format(
            self._value(data, "BuildingCount"), self._value(data, "ZoneCount"),
            self._value(data, "DeviceCount"), self._value(data, "OnlineDevices")))
        print("  +----------------------+----------------------+----------------------+----------------------+")

        print("\n  LIVE STATUS")
        print("  +----------------------+----------------------+----------------------+----------------------+")
        print("  | OPEN ALERTS: {:<9} | OPEN WORK ORDERS: {:<4} | ASSIGNED: {:<10} | OFFLINE DEVICES: {:<7} |".format(
            self._value(data, "OpenAlerts"), self._value(data, "OpenWorkOrders"),
            self._value(data, "AssignedWorkOrders"), self._value(data, "OfflineDevices")))
        print("  +----------------------+----------------------+----------------------+----------------------+")
        print("  | TECHNICIANS AVAILABLE: {:<5} | TECHNICIANS BUSY: {:<10} | CLOSED WORK ORDERS: {:<5} |".format(
            self._value(data, "AvailableTechnicians"), self._value(data, "BusyTechnicians"),
            self._value(data, "ClosedWorkOrders")))
        print("  +-----------------------------+-----------------------------+-----------------------------+")

        print("\n  TODAY'S ENERGY")
        print("  Energy consumed : {} kWh".format(self._value(data, "TodayEnergyKWh")))
        print("  Estimated cost  : Rs. {}".format(self._value(data, "TodayEnergyCost")))

        print("\n  ACTIVE ALERTS  (latest 5 open alerts)")
        self._line()
        alerts = data.get("LatestAlerts", [])
        if not alerts:
            print("  No open alerts. All monitored conditions are within configured limits.")
        else:
            for alert in alerts:
                print("  [ALERT #{AlertID}] {Message}".format(**alert))
                print("      Device: {} | Zone: {} | Building: {} | Since: {}".format(
                    alert.get("DeviceCode"), alert.get("ZoneName"),
                    alert.get("BuildingName"), alert.get("CreatedAt")))
        self._line()

        print("\n  PENDING WORK ORDERS  (open / assigned, latest 5)")
        self._line()
        work_orders = data.get("PendingWorkOrders", [])
        if not work_orders:
            print("  No pending work orders.")
        else:
            for order in work_orders:
                technician = order.get("TechnicianName") or "Not assigned"
                print("  WO #{:<4} | {:<9} | Device: {:<14} | Technician: {}".format(
                    order.get("WorkOrderID"), order.get("Status"),
                    order.get("DeviceCode"), technician))
                print("      {}".format(order.get("Description")))
        self._line()

        print("\n  TECHNICIAN AVAILABILITY")
        technicians = data.get("Technicians", [])
        if not technicians:
            print("  No technicians registered.")
        else:
            available = [t for t in technicians if t.get("Availability") == "Available"]
            busy = [t for t in technicians if t.get("Availability") == "Busy"]
            print("  Available: " + (", ".join(t.get("TechnicianName", "") for t in available) or "None"))
            print("  Busy     : " + (", ".join(t.get("TechnicianName", "") for t in busy) or "None"))

        print("\n  RECENT SENSOR READINGS")
        self._line()
        readings = data.get("RecentReadings", [])
        if not readings:
            print("  No sensor readings recorded yet.")
        else:
            for reading in readings:
                print("  #{:<5} | {:<14} | {:<12} | {} {} | {}".format(
                    reading.get("ReadingID"), reading.get("DeviceCode"),
                    reading.get("DeviceType"), reading.get("ReadingValue"),
                    reading.get("Unit"), reading.get("RecordedAt")))
        self._line("=", 88)

    @staticmethod
    def show_menu():
        print("\n  MAIN MENU")
        print("  1. Building & device setup")
        print("  2. Sensor monitoring & alerts")
        print("  3. Maintenance & technicians")
        print("  4. Energy & reports")
        print("  5. Records & activity logs")
        print("  D. Refresh dashboard")
        print("  0. Exit")
        print("  " + "-" * 58)
        print("  Select a category to open its operations.")

    @staticmethod
    def show_submenu(title, options):
        print(f"\n  {title.upper()}")
        for key, description in options:
            print(f"  {key}. {description}")
        print("  B. Back to dashboard")

    def building_setup_menu(self):
        self.show_submenu("Building & device setup", [
            ("1", "Register building"), ("2", "Register zone"), ("3", "Register device")])
        choice = input("  Select an operation: ").strip().lower()
        if choice == "1":
            rid = self.service.register_building(input("Building name: "), input("Address: "))
            print(f"Building registered. ID = {rid}")
        elif choice == "2":
            rid = self.service.register_zone(self._int("Building ID: "), input("Zone name: "), input("Area (sq.m): "))
            print(f"Zone registered. ID = {rid}")
        elif choice == "3":
            rid = self.service.register_device(self._int("Zone ID: "), input("Device code: "), input("Type (POWER/TEMPERATURE/OCCUPANCY): "))
            print(f"Device registered. ID = {rid}")
        elif choice != "b":
            print("Invalid selection. Choose 1, 2, 3 or B.")

    def sensor_menu(self):
        self.show_submenu("Sensor monitoring & alerts", [
            ("1", "Create threshold rule"), ("2", "Add sensor reading"),
            ("3", "Simulate sensor readings"), ("4", "Run offline-device check")])
        choice = input("  Select an operation: ").strip().lower()
        if choice == "1":
            name = input("Rule name: ")
            metric = input("Metric (POWER/TEMPERATURE/OCCUPANCY): ")
            low = input("Minimum (blank for none): ") or None
            high = input("Maximum (blank for none): ") or None
            ids = [int(x.strip()) for x in input("Device IDs (comma separated): ").split(",") if x.strip()]
            rid = self.service.create_threshold_rule(name, metric, low, high, ids)
            print(f"Threshold rule created. ID = {rid}")
        elif choice == "2":
            rid = self.service.add_reading(self._int("Device ID: "), input("Value: "), input("Unit: "), "Facility Manager")
            print(f"Reading saved. ID = {rid}")
        elif choice == "3":
            ids = self.service.simulate_readings(self._int("Number of readings (1-100): "))
            print(f"Generated reading IDs: {ids}")
        elif choice == "4":
            print("Devices marked offline:", self.service.mark_offline_devices())
        elif choice != "b":
            print("Invalid selection. Choose 1-4 or B.")

    def maintenance_menu(self):
        self.show_submenu("Maintenance & technicians", [
            ("1", "Create work order"), ("2", "Assign work order to technician"),
            ("3", "Close work order")])
        choice = input("  Select an operation: ").strip().lower()
        if choice == "1":
            rid = self.service.create_work_order(self._int("Device ID: "), input("Problem description: "))
            print(f"Work order created. ID = {rid}")
        elif choice == "2":
            self.service.assign_work_order(self._int("Work order ID: "), self._int("Technician ID: "))
            print("Work order assigned.")
        elif choice == "3":
            self.service.close_work_order(self._int("Work order ID: "))
            print("Work order closed; technician is available again.")
        elif choice != "b":
            print("Invalid selection. Choose 1, 2, 3 or B.")

    def reports_menu(self):
        self.show_submenu("Energy & reports", [
            ("1", "Calculate zone energy and cost"),
            ("2", "R1 - Energy per zone per day"),
            ("3", "R2 - Offline devices"),
            ("4", "R3 - Work orders by status")])
        choice = input("  Select an operation: ").strip().lower()
        if choice == "1":
            zone_id = self._int("Zone ID: ")
            start = datetime.combine(date.fromisoformat(input("Start date (YYYY-MM-DD): ")), time.min)
            end = datetime.combine(date.fromisoformat(input("End date exclusive (YYYY-MM-DD): ")), time.min)
            result = self.service.calculate_zone_energy_cost(zone_id, start, end)
            print(f"Energy: {result['energy_kwh']} kWh | Cost: Rs. {result['cost']}")
        elif choice == "2":
            report_date = date.fromisoformat(input("Date (YYYY-MM-DD): "))
            self._print_rows(self.service.report_energy_per_zone_day(report_date))
        elif choice == "3":
            self._print_rows(self.service.report_offline_devices())
        elif choice == "4":
            self._print_rows(self.service.report_work_orders_by_status())
        elif choice != "b":
            print("Invalid selection. Choose 1-4 or B.")

    def records_menu(self):
        self.show_submenu("Records & activity logs", [
            ("1", "View master records"), ("2", "MongoDB activity logs")])
        choice = input("  Select an operation: ").strip().lower()
        if choice == "1":
            print("-- Buildings --"); self._print_rows(self.service.list_buildings())
            print("-- Zones --"); self._print_rows(self.service.list_zones())
            print("-- Devices --"); self._print_rows(self.service.list_devices())
            print("-- Technicians --"); self._print_rows(self.service.list_technicians())
            print("-- Work orders --"); self._print_rows(self.service.list_work_orders())
        elif choice == "2":
            log = self.service.activity_log
            print("-- Recent activity --"); self._print_rows(log.recent())
            print("-- Counts by operation --"); self._print_rows(log.count_by_operation())
            record_id = input("Optional: search by related record ID (Enter to skip): ").strip()
            if record_id:
                self._print_rows(log.find_by_record_id(record_id))
            if input("Search by date range too? (y/n): ").strip().lower() == "y":
                start = datetime.fromisoformat(input("Start datetime (YYYY-MM-DD): "))
                end = datetime.fromisoformat(input("End datetime (YYYY-MM-DD): ")) + timedelta(days=1)
                self._print_rows(log.find_by_date_range(start, end))
        elif choice != "b":
            print("Invalid selection. Choose 1, 2 or B.")

    def run(self):
        actions = {
            "1": self.building_setup_menu,
            "2": self.sensor_menu,
            "3": self.maintenance_menu,
            "4": self.reports_menu,
            "5": self.records_menu,
        }
        while True:
            try:
                self.show_dashboard()
                self.show_menu()
                choice = input("  Select a category: ").strip().lower()
                if choice in actions:
                    actions[choice]()
                elif choice == "d":
                    continue
                elif choice == "0":
                    print("Exiting Smart Building Monitor. Goodbye!")
                    break
                else:
                    print("Invalid option. Choose 0-5 or D.")
                if choice != "0":
                    input("\nPress Enter to return to the dashboard...")
            except (ValueError, SmartBuildingError, FileNotFoundError) as exc:
                print(f"\nUnable to complete operation: {exc}")
                input("Press Enter to return to the dashboard...")
            except Exception as exc:
                print(f"\nUnexpected error: {exc}")
                input("Press Enter to return to the dashboard...")


def main():
    try:
        connection = DBConnection.get_connection()
        activity_log = ActivityLogDAO()
        service = SmartBuildingServiceImpl(connection, activity_log)
        MainModule(service).run()
    except Exception as exc:
        print(f"Could not start application: {exc}")
        print("Check config.ini, SQL Server, MongoDB and the ODBC driver.")
    finally:
        DBConnection.close_connection()
        MongoConnection.close_connection()


if __name__ == "__main__":
    main()
