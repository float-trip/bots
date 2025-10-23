import os

import yaml
from sqlitedict import SqliteDict

current_dir = os.path.dirname(os.path.realpath(__file__))
config_path = os.path.join(current_dir, "config.yaml")


def load_config():
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def get_dict(tablename):
    return SqliteDict(f"{config['data_dir']}/db.sqlite", tablename=tablename, autocommit=True)


class Data:
    def __init__(self, dict_name, defaults):
        self.info = get_dict(dict_name)

        for key, value in defaults.items():
            if key not in self.info:
                self.info[key] = value


config = load_config()
bussyboy_data = Data("bussyboy_info", {"last_run": 0, "last_processed": 0})
marseygen_data = Data("marseygen_info", {"last_processed": 0})
marseygen_wpd_data = Data("marseygen_wpd_info", {"last_processed": 0})

if __name__ == "__main__":
    print(marseygen_data.info["last_processed"])
