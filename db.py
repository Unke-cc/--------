from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor

from config import Config


def get_connection():
    return pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        charset="utf8mb4",
        cursorclass=DictCursor,
        autocommit=False,
    )


@contextmanager
def db_cursor():
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def fetch_all(sql, params=None):
    with db_cursor() as cursor:
        cursor.execute(sql, params or {})
        return cursor.fetchall()


def fetch_one(sql, params=None):
    with db_cursor() as cursor:
        cursor.execute(sql, params or {})
        return cursor.fetchone()


def execute(sql, params=None):
    with db_cursor() as cursor:
        cursor.execute(sql, params or {})
        return cursor.lastrowid
