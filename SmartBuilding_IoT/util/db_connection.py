import pyodbc
from util.config_reader import ConfigReader


class DBConnection:
    _connection = None

    @classmethod
    def get_connection(cls):
        if cls._connection is None:
            cfg = ConfigReader.read()["sql_server"]
            if cfg.getboolean("trusted_connection", fallback=True):
                connection_string = (
                    f"DRIVER={{{cfg.get('driver')}}};SERVER={cfg.get('server')};"
                    f"DATABASE={cfg.get('database')};Trusted_Connection=yes;"
                    f"Encrypt={cfg.get('encrypt', 'no')};"
                    f"TrustServerCertificate={cfg.get('trust_server_certificate', 'yes')}"
                )
            else:
                connection_string = (
                    f"DRIVER={{{cfg.get('driver')}}};SERVER={cfg.get('server')};"
                    f"DATABASE={cfg.get('database')};UID={cfg.get('username')};"
                    f"PWD={cfg.get('password')};Encrypt={cfg.get('encrypt', 'no')};"
                    f"TrustServerCertificate={cfg.get('trust_server_certificate', 'yes')}"
                )
            cls._connection = pyodbc.connect(connection_string)
        return cls._connection

    @classmethod
    def close_connection(cls):
        if cls._connection is not None:
            cls._connection.close()
            cls._connection = None
