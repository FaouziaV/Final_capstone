IF DB_ID('SmartBuildingDB') IS NULL CREATE DATABASE SmartBuildingDB;
GO
USE SmartBuildingDB;
GO
-- Re-runnable development reset. This drops only this project's tables.
DROP VIEW IF EXISTS dbo.vw_EnergyPerZoneDay;
GO
DROP TABLE IF EXISTS dbo.WorkOrder, dbo.Alert, dbo.DeviceThresholdRule, dbo.ThresholdRule,
                     dbo.Reading, dbo.Device, dbo.Technician, dbo.Zone, dbo.Building;
GO
CREATE TABLE dbo.Building (
    BuildingID INT IDENTITY(1,1) PRIMARY KEY,
    BuildingName NVARCHAR(100) NOT NULL UNIQUE,
    Address NVARCHAR(250) NOT NULL
);
CREATE TABLE dbo.Zone (
    ZoneID INT IDENTITY(1,1) PRIMARY KEY,
    BuildingID INT NOT NULL REFERENCES dbo.Building(BuildingID),
    ZoneName NVARCHAR(100) NOT NULL,
    AreaSqM DECIMAL(12,2) NOT NULL CHECK (AreaSqM > 0),
    CONSTRAINT UQ_Zone_Building_Name UNIQUE(BuildingID, ZoneName)
);
CREATE TABLE dbo.Device (
    DeviceID INT IDENTITY(1,1) PRIMARY KEY,
    ZoneID INT NOT NULL REFERENCES dbo.Zone(ZoneID),
    DeviceCode NVARCHAR(40) NOT NULL UNIQUE,
    DeviceType NVARCHAR(20) NOT NULL CHECK(DeviceType IN ('POWER','TEMPERATURE','OCCUPANCY')),
    Status NVARCHAR(20) NOT NULL DEFAULT 'Online' CHECK(Status IN ('Online','Offline')),
    LastSeen DATETIME2 NULL
);
CREATE TABLE dbo.Reading (
    ReadingID BIGINT IDENTITY(1,1) PRIMARY KEY,
    DeviceID INT NOT NULL REFERENCES dbo.Device(DeviceID),
    ReadingValue DECIMAL(18,4) NOT NULL,
    Unit NVARCHAR(20) NOT NULL,
    RecordedAt DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
CREATE TABLE dbo.ThresholdRule (
    RuleID INT IDENTITY(1,1) PRIMARY KEY,
    RuleName NVARCHAR(100) NOT NULL UNIQUE,
    Metric NVARCHAR(20) NOT NULL CHECK(Metric IN ('POWER','TEMPERATURE','OCCUPANCY')),
    MinValue DECIMAL(18,4) NULL,
    MaxValue DECIMAL(18,4) NULL,
    CHECK(MinValue IS NOT NULL OR MaxValue IS NOT NULL),
    CHECK(MinValue IS NULL OR MaxValue IS NULL OR MinValue < MaxValue)
);
CREATE TABLE dbo.DeviceThresholdRule (
    DeviceID INT NOT NULL REFERENCES dbo.Device(DeviceID),
    RuleID INT NOT NULL REFERENCES dbo.ThresholdRule(RuleID),
    CONSTRAINT PK_DeviceThresholdRule PRIMARY KEY(DeviceID, RuleID)
);
CREATE TABLE dbo.Alert (
    AlertID BIGINT IDENTITY(1,1) PRIMARY KEY,
    DeviceID INT NOT NULL REFERENCES dbo.Device(DeviceID),
    RuleID INT NOT NULL REFERENCES dbo.ThresholdRule(RuleID),
    ReadingID BIGINT NOT NULL REFERENCES dbo.Reading(ReadingID),
    Message NVARCHAR(300) NOT NULL,
    Status NVARCHAR(20) NOT NULL DEFAULT 'Open' CHECK(Status IN ('Open','Acknowledged','Resolved')),
    CreatedAt DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
CREATE TABLE dbo.Technician (
    TechnicianID INT IDENTITY(1,1) PRIMARY KEY,
    TechnicianName NVARCHAR(100) NOT NULL,
    Phone NVARCHAR(25) NOT NULL UNIQUE,
    Availability NVARCHAR(20) NOT NULL DEFAULT 'Available' CHECK(Availability IN ('Available','Busy'))
);
CREATE TABLE dbo.WorkOrder (
    WorkOrderID INT IDENTITY(1,1) PRIMARY KEY,
    DeviceID INT NOT NULL REFERENCES dbo.Device(DeviceID),
    TechnicianID INT NULL REFERENCES dbo.Technician(TechnicianID),
    Description NVARCHAR(300) NOT NULL,
    Status NVARCHAR(20) NOT NULL DEFAULT 'Open' CHECK(Status IN ('Open','Assigned','Closed')),
    CreatedAt DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    AssignedAt DATETIME2 NULL,
    ClosedAt DATETIME2 NULL
);
GO
CREATE VIEW dbo.vw_EnergyPerZoneDay AS
SELECT b.BuildingName, z.ZoneName, CAST(r.RecordedAt AS DATE) AS ReadingDate,
       SUM(r.ReadingValue) AS EnergyKWh,
       CAST(CASE WHEN SUM(r.ReadingValue) <= 100
                 THEN SUM(r.ReadingValue) * 5.00
                 ELSE 100 * 5.00 + (SUM(r.ReadingValue)-100) * 8.00 END AS DECIMAL(18,2)) AS EnergyCost
FROM dbo.Reading r
JOIN dbo.Device d ON d.DeviceID=r.DeviceID
JOIN dbo.Zone z ON z.ZoneID=d.ZoneID
JOIN dbo.Building b ON b.BuildingID=z.BuildingID
WHERE d.DeviceType='POWER'
GROUP BY b.BuildingName,z.ZoneName,CAST(r.RecordedAt AS DATE);
GO
