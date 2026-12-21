# IoT Smart Building Energy and Occupancy Monitor

Python console application for the Hexaware case study. It uses Microsoft SQL Server for relational records and MongoDB for the activity log.

# Project Description

The **IoT Smart Building Energy and Occupancy Monitor** is a Python-based console application designed to monitor building zones and IoT devices. It records power, temperature and occupancy readings, detects abnormal conditions using threshold rules, generates alerts and identifies offline devices. It also supports maintenance work-order management, technician assignment, energy consumption and cost calculation, and operational reports. SQL Server is used to store structured data, while MongoDB maintains activity logs.

## 1. Technology
- Python 3.13 (Python 3.11+ should also run this code)
- SQL Server + T-SQL through `pyodbc`
- MongoDB through `pymongo`
- `unittest` for tests
- `decimal.Decimal` for monetary calculations (no floating-point money)

## 2. Project structure

```text
SmartBuilding_IoT/
├── entity/                 # Domain model classes
├── dao/                    # SQL service and MongoDB activity-log DAO
├── exception/              # Custom exceptions
├── util/                   # Configuration and DB connections
├── main/                   # Menu-driven console application
├── tests/                  # Unit tests
├── sql/
│   ├── 01_create_tables.sql
│   ├── 02_sample_data.sql
│   └── 03_reports.sql
├── ER_DIAGRAM.md
├── config.ini.example
├── requirements.txt
└── README.md
```

## 3. Setup

1. Install Python 3.13 and Microsoft ODBC Driver 18 for SQL Server.
2. Make sure SQL Server is running. Create/refresh the database by running `sql/01_create_tables.sql` in SSMS. **This development script drops and recreates this project's tables. Do not run it against a database containing data you need.**
3. Run `sql/02_sample_data.sql` to insert sample rows. Run `sql/03_reports.sql` to view the three report queries.
4. Install and start MongoDB locally, or use a MongoDB Atlas URI.
5. Copy `config.ini.example` to `config.ini`. Update server, database, driver, MongoDB URI and database name. For SQL Server Windows Authentication, leave `trusted_connection=yes`. For SQL username/password authentication, set it to `no` and add `username=...` and `password=...` under `[sql_server]`.
6. Open a terminal in the project root:

```powershell
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
Copy-Item config.ini.example config.ini
```

Edit `config.ini` before running.

## 4. Run

```powershell
py -m main.main_module
```

The grouped menu covers FR1–FR5, the three required reports and the MongoDB activity log. Choose a category, then choose an operation from its submenu. All SQL parameters are passed with `?` placeholders.

## 5. Tests

```powershell
py -m unittest discover -s tests -v
```

The unit tests cover validation, threshold input rules, tariff calculations and not-found handling. The service is designed for SQL Server; the test suite isolates business validation/calculation checks so it can run without a live database.

## 6. Business rules and assumptions

- BR1: temperature readings must be -50 to 100 °C; power readings 0 to 100000 kWh; occupancy readings 0 to 10000 persons. The demo reading of 900 °C is rejected.
- BR2: an online device with no reading for 30 minutes is marked Offline under **Sensor monitoring & alerts**.
- BR3: for the same device and threshold rule, only one alert is created in a rolling five-minute period.
- BR4: only technicians whose availability is `Available` can be assigned. On assignment they become `Busy`; closing the work order makes them `Available` again.
- Work order lifecycle: Open → Assigned → Closed.
- Energy tariff assumption: first 100 kWh at ₹5.00/kWh and consumption above 100 kWh at ₹8.00/kWh. Change these two rates in `calculate_zone_energy_cost` and the SQL view if your trainer gives different slab rates.
- The case study does not prescribe physical sensor ranges or tariff rates; these values are documented assumptions.
- The simulator generates representative values for registered online devices. The optional continuous timer-based simulator is not enabled by default.
- MongoDB logs each successful operation and supports lookup by record ID, date range, and aggregation by operation type. The **Records & activity logs** category demonstrates recent logs and operation counts.

## 7. MongoDB activity log

Collection: `activity_log`. Each document contains `operation`, `record_id`, `performed_by`, `occurred_at`, and a `details` subdocument. MongoDB URI and database name are read from `config.ini`; credentials are not stored in source code.

## 8. Demo checklist

1. Register a building, zone and temperature device.
2. Add a reading of `900` with unit `C` and show that BR1 rejects it.
3. Create a temperature threshold rule and link it to the device; add repeated breach readings within five minutes and show alert suppression.
4. Create a work order, assign an available technician, then close it. Show the technician availability changes.
5. Show offline-device sweep and the offline-device report.
6. Show energy per zone per day, work orders by status and MongoDB activity counts.

## 9. Important implementation note

SQL Server commits happen before the MongoDB activity document is inserted. If MongoDB is temporarily unavailable, the console warns that the business operation succeeded but its log write failed. In a production system, use an outbox/retry pattern to guarantee eventual log delivery.


## Console operations dashboard

The application opens with a live operations dashboard followed by a compact grouped menu:

1. **Building & device setup** — register buildings, zones and devices.
2. **Sensor monitoring & alerts** — create threshold rules, add readings, simulate readings and run the offline-device check.
3. **Maintenance & technicians** — create, assign and close work orders.
4. **Energy & reports** — calculate zone energy/cost and run reports R1–R3.
5. **Records & activity logs** — view master records and MongoDB activity logs.

Choose a category, then choose the required operation in its submenu. Press `B` to return from a submenu, `D` to refresh the dashboard, or `0` to exit. After each operation, press Enter to return to the dashboard. All original operations and database layers remain available; only the menu organization has changed.
