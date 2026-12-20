USE SmartBuildingDB;
GO
-- R1: Energy used per zone per day (view)
SELECT * FROM dbo.vw_EnergyPerZoneDay ORDER BY ReadingDate DESC, BuildingName, ZoneName;
-- R2: Devices currently offline
SELECT d.DeviceID,d.DeviceCode,d.DeviceType,d.LastSeen,z.ZoneName,b.BuildingName
FROM Device d JOIN Zone z ON z.ZoneID=d.ZoneID JOIN Building b ON b.BuildingID=z.BuildingID
WHERE d.Status='Offline';
-- R3: Work orders grouped by lifecycle status
SELECT Status,COUNT(*) AS WorkOrderCount FROM WorkOrder GROUP BY Status;
GO
