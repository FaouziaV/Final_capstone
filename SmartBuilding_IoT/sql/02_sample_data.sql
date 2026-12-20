USE SmartBuildingDB;
GO
INSERT INTO Building(BuildingName,Address) VALUES
('Tech Park A','Coimbatore'),('Business Centre B','Chennai'),('Innovation Hub','Bengaluru'),
('Green Tower','Hyderabad'),('Central Plaza','Pune');
INSERT INTO Zone(BuildingID,ZoneName,AreaSqM) VALUES
(1,'Lobby',150),(1,'Floor 1',500),(2,'Server Room',80),(3,'Cafeteria',220),(4,'Floor 2',450);
INSERT INTO Device(ZoneID,DeviceCode,DeviceType,Status,LastSeen) VALUES
(1,'PWR-001','POWER','Online',SYSDATETIME()),(1,'TMP-001','TEMPERATURE','Online',SYSDATETIME()),
(2,'PWR-002','POWER','Online',SYSDATETIME()),(2,'OCC-001','OCCUPANCY','Online',SYSDATETIME()),
(3,'PWR-003','POWER','Online',SYSDATETIME()),(3,'TMP-002','TEMPERATURE','Online',DATEADD(MINUTE,-45,SYSDATETIME())),
(4,'PWR-004','POWER','Online',SYSDATETIME()),(5,'PWR-005','POWER','Online',SYSDATETIME());
INSERT INTO ThresholdRule(RuleName,Metric,MinValue,MaxValue) VALUES
('Temperature comfort','TEMPERATURE',18,30),('Power high usage','POWER',NULL,12),
('Occupancy limit','OCCUPANCY',NULL,60),('Temperature critical','TEMPERATURE',NULL,40),
('Power minimum','POWER',1,NULL);
INSERT INTO DeviceThresholdRule(DeviceID,RuleID) VALUES
(2,1),(2,4),(6,1),(6,4),(1,2),(3,2),(5,2),(4,3),(1,5),(3,5),(5,5);
INSERT INTO Technician(TechnicianName,Phone,Availability) VALUES
('Arun','9000000001','Available'),('Bala','9000000002','Available'),('Charan','9000000003','Available'),
('Divya','9000000004','Available'),('Esha','9000000005','Available');
INSERT INTO Reading(DeviceID,ReadingValue,Unit,RecordedAt) VALUES
(1,12,'kWh',SYSDATETIME()),(1,8,'kWh',DATEADD(HOUR,-1,SYSDATETIME())),
(2,25,'C',SYSDATETIME()),(2,28,'C',DATEADD(HOUR,-1,SYSDATETIME())),
(3,45,'kWh',SYSDATETIME()),(3,38,'kWh',DATEADD(HOUR,-1,SYSDATETIME())),
(4,25,'persons',SYSDATETIME()),(4,42,'persons',DATEADD(HOUR,-1,SYSDATETIME())),
(5,9,'kWh',SYSDATETIME()),(5,11,'kWh',DATEADD(HOUR,-1,SYSDATETIME())),
(6,27,'C',DATEADD(MINUTE,-45,SYSDATETIME())),(7,14,'kWh',SYSDATETIME()),
(7,10,'kWh',DATEADD(HOUR,-1,SYSDATETIME())),(8,5,'kWh',SYSDATETIME()),(8,7,'kWh',DATEADD(HOUR,-1,SYSDATETIME()));
INSERT INTO WorkOrder(DeviceID,Description,Status) VALUES
(6,'Temperature sensor is not reporting','Open'),(1,'Inspect power meter','Open'),
(3,'Check high energy usage','Assigned'),(4,'Inspect occupancy sensor','Closed'),(5,'Routine inspection','Open');
UPDATE WorkOrder SET TechnicianID=1,AssignedAt=SYSDATETIME() WHERE WorkOrderID=3;
UPDATE Technician SET Availability='Busy' WHERE TechnicianID=1;
GO
