from configparser import ConfigParser
from pathlib import Path


class ConfigReader:
    @staticmethod
    def read(path: str = "config.ini") -> ConfigParser:
        config_path = Path(path)
        if not config_path.exists():
            raise FileNotFoundError(
                f"{config_path} not found. Copy config.ini.example to config.ini and update it."
            )
        parser = ConfigParser()
        parser.read(config_path)
        return parser
