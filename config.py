import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


def load_dotenv_file():
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


load_dotenv_file()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "covid-dashboard-course-secret")
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "huwenkai")
    DB_NAME = os.getenv("DB_NAME", "covid_dashboard")
    FLASK_HOST = os.getenv("FLASK_HOST", "127.0.0.1")
    FLASK_PORT = int(os.getenv("FLASK_PORT", "8000"))

    OWID_CSV_URL = "https://covid.ourworldindata.org/data/owid-covid-data.csv"


def mysql_config(database=True):
    config = {
        "host": Config.DB_HOST,
        "port": Config.DB_PORT,
        "user": Config.DB_USER,
        "password": Config.DB_PASSWORD,
        "charset": "utf8mb4",
        "cursorclass": None,
        "autocommit": False,
    }
    if database:
        config["database"] = Config.DB_NAME
    return config
