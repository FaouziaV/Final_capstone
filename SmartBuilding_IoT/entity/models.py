"""Simple encapsulated entity classes. They contain data only, not business logic."""


class Building:
    def __init__(self, building_id=None, name="", address=""):
        self._building_id, self._name, self._address = building_id, name, address
    @property
    def building_id(self): return self._building_id
    @building_id.setter
    def building_id(self, value): self._building_id = value
    @property
    def name(self): return self._name
    @name.setter
    def name(self, value): self._name = value
    @property
    def address(self): return self._address
    @address.setter
    def address(self, value): self._address = value


class Zone:
    def __init__(self, zone_id=None, building_id=None, name="", area_sq_m=0):
        self._zone_id, self._building_id, self._name, self._area_sq_m = zone_id, building_id, name, area_sq_m
    @property
    def zone_id(self): return self._zone_id
    @zone_id.setter
    def zone_id(self, value): self._zone_id = value
    @property
    def building_id(self): return self._building_id
    @building_id.setter
    def building_id(self, value): self._building_id = value
    @property
    def name(self): return self._name
    @name.setter
    def name(self, value): self._name = value
    @property
    def area_sq_m(self): return self._area_sq_m
    @area_sq_m.setter
    def area_sq_m(self, value): self._area_sq_m = value


class Device:
    def __init__(self, device_id=None, zone_id=None, device_code="", device_type="POWER", status="Online", last_seen=None):
        self._device_id, self._zone_id, self._device_code = device_id, zone_id, device_code
        self._device_type, self._status, self._last_seen = device_type, status, last_seen
    @property
    def device_id(self): return self._device_id
    @device_id.setter
    def device_id(self, value): self._device_id = value
    @property
    def zone_id(self): return self._zone_id
    @zone_id.setter
    def zone_id(self, value): self._zone_id = value
    @property
    def device_code(self): return self._device_code
    @device_code.setter
    def device_code(self, value): self._device_code = value
    @property
    def device_type(self): return self._device_type
    @device_type.setter
    def device_type(self, value): self._device_type = value
    @property
    def status(self): return self._status
    @status.setter
    def status(self, value): self._status = value
    @property
    def last_seen(self): return self._last_seen
    @last_seen.setter
    def last_seen(self, value): self._last_seen = value


class Reading:
    def __init__(self, reading_id=None, device_id=None, value=0, unit="", recorded_at=None):
        self._reading_id, self._device_id, self._value = reading_id, device_id, value
        self._unit, self._recorded_at = unit, recorded_at
    @property
    def reading_id(self): return self._reading_id
    @reading_id.setter
    def reading_id(self, value): self._reading_id = value
    @property
    def device_id(self): return self._device_id
    @device_id.setter
    def device_id(self, value): self._device_id = value
    @property
    def value(self): return self._value
    @value.setter
    def value(self, value): self._value = value
    @property
    def unit(self): return self._unit
    @unit.setter
    def unit(self, value): self._unit = value
    @property
    def recorded_at(self): return self._recorded_at
    @recorded_at.setter
    def recorded_at(self, value): self._recorded_at = value


class ThresholdRule:
    def __init__(self, rule_id=None, name="", metric="", min_value=None, max_value=None):
        self._rule_id, self._name, self._metric = rule_id, name, metric
        self._min_value, self._max_value = min_value, max_value
    @property
    def rule_id(self): return self._rule_id
    @rule_id.setter
    def rule_id(self, value): self._rule_id = value
    @property
    def name(self): return self._name
    @name.setter
    def name(self, value): self._name = value
    @property
    def metric(self): return self._metric
    @metric.setter
    def metric(self, value): self._metric = value
    @property
    def min_value(self): return self._min_value
    @min_value.setter
    def min_value(self, value): self._min_value = value
    @property
    def max_value(self): return self._max_value
    @max_value.setter
    def max_value(self, value): self._max_value = value


class Alert:
    def __init__(self, alert_id=None, device_id=None, rule_id=None, reading_id=None, message="", status="Open"):
        self._alert_id, self._device_id, self._rule_id = alert_id, device_id, rule_id
        self._reading_id, self._message, self._status = reading_id, message, status
    @property
    def alert_id(self): return self._alert_id
    @alert_id.setter
    def alert_id(self, value): self._alert_id = value
    @property
    def device_id(self): return self._device_id
    @device_id.setter
    def device_id(self, value): self._device_id = value
    @property
    def rule_id(self): return self._rule_id
    @rule_id.setter
    def rule_id(self, value): self._rule_id = value
    @property
    def reading_id(self): return self._reading_id
    @reading_id.setter
    def reading_id(self, value): self._reading_id = value
    @property
    def message(self): return self._message
    @message.setter
    def message(self, value): self._message = value
    @property
    def status(self): return self._status
    @status.setter
    def status(self, value): self._status = value


class Technician:
    def __init__(self, technician_id=None, name="", phone="", availability="Available"):
        self._technician_id, self._name, self._phone = technician_id, name, phone
        self._availability = availability
    @property
    def technician_id(self): return self._technician_id
    @technician_id.setter
    def technician_id(self, value): self._technician_id = value
    @property
    def name(self): return self._name
    @name.setter
    def name(self, value): self._name = value
    @property
    def phone(self): return self._phone
    @phone.setter
    def phone(self, value): self._phone = value
    @property
    def availability(self): return self._availability
    @availability.setter
    def availability(self, value): self._availability = value


class WorkOrder:
    def __init__(self, work_order_id=None, device_id=None, technician_id=None, description="", status="Open"):
        self._work_order_id, self._device_id, self._technician_id = work_order_id, device_id, technician_id
        self._description, self._status = description, status
    @property
    def work_order_id(self): return self._work_order_id
    @work_order_id.setter
    def work_order_id(self, value): self._work_order_id = value
    @property
    def device_id(self): return self._device_id
    @device_id.setter
    def device_id(self, value): self._device_id = value
    @property
    def technician_id(self): return self._technician_id
    @technician_id.setter
    def technician_id(self, value): self._technician_id = value
    @property
    def description(self): return self._description
    @description.setter
    def description(self, value): self._description = value
    @property
    def status(self): return self._status
    @status.setter
    def status(self, value): self._status = value
