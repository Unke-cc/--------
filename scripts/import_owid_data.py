import argparse
from datetime import date
import json
import math
import sys
import tempfile
import urllib.request
from datetime import datetime
from pathlib import Path

import pandas as pd
import pymysql
from pymysql.cursors import DictCursor

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from config import Config  # noqa: E402


CASE_COLUMNS = [
    "total_cases",
    "new_cases",
    "new_cases_smoothed",
    "total_deaths",
    "new_deaths",
    "new_deaths_smoothed",
    "total_cases_per_million",
    "new_cases_per_million",
    "total_deaths_per_million",
    "new_deaths_per_million",
    "reproduction_rate",
]

VACCINATION_COLUMNS = [
    "total_vaccinations",
    "people_vaccinated",
    "people_fully_vaccinated",
    "total_boosters",
    "new_vaccinations",
    "new_vaccinations_smoothed",
    "total_vaccinations_per_hundred",
    "people_vaccinated_per_hundred",
    "people_fully_vaccinated_per_hundred",
    "total_boosters_per_hundred",
]

MEDICAL_COLUMNS = [
    "icu_patients",
    "icu_patients_per_million",
    "hosp_patients",
    "hosp_patients_per_million",
    "weekly_icu_admissions",
    "weekly_icu_admissions_per_million",
    "weekly_hosp_admissions",
    "weekly_hosp_admissions_per_million",
    "total_tests",
    "new_tests",
    "positive_rate",
    "tests_per_case",
]

POLICY_COLUMNS = ["stringency_index", "reproduction_rate"]

LOCATION_COLUMNS = [
    "population",
    "population_density",
    "median_age",
    "aged_65_older",
    "aged_70_older",
    "gdp_per_capita",
    "life_expectancy",
    "human_development_index",
]

PROFILE_COLUMNS = [
    "extreme_poverty",
    "cardiovasc_death_rate",
    "diabetes_prevalence",
    "female_smokers",
    "male_smokers",
    "handwashing_facilities",
    "hospital_beds_per_thousand",
]


def mysql_connection(database=True):
    kwargs = {
        "host": Config.DB_HOST,
        "port": Config.DB_PORT,
        "user": Config.DB_USER,
        "password": Config.DB_PASSWORD,
        "charset": "utf8mb4",
        "cursorclass": DictCursor,
        "autocommit": False,
    }
    if database:
        kwargs["database"] = Config.DB_NAME
    return pymysql.connect(**kwargs)


def ensure_database():
    # 执行 schema.sql，确保业务表、角色表和默认用户都存在。
    schema_path = ROOT_DIR / "database" / "schema.sql"
    statements = [s.strip() for s in schema_path.read_text(encoding="utf-8").split(";") if s.strip()]
    connection = mysql_connection(database=False)
    try:
        with connection.cursor() as cursor:
            for statement in statements:
                cursor.execute(statement)
        connection.commit()
    finally:
        connection.close()


def download_csv():
    target = Path(tempfile.gettempdir()) / "owid-covid-data.csv"
    urllib.request.urlretrieve(Config.OWID_CSV_URL, target)
    return target


def clean_value(value):
    # 将 pandas 的空值、日期类型统一转换成 MySQL 可写入的值。
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def number_or_none(value, integer=False):
    value = clean_value(value)
    if value is None or value == "":
        return None
    if integer:
        return int(float(value))
    return float(value)


def text_or_none(value):
    value = clean_value(value)
    if value is None:
        return None
    return str(value)


def upsert_many(cursor, sql, rows, batch_size=1000):
    # 大表按批次写入，降低单次 executemany 的内存和事务压力。
    if not rows:
        return
    for start in range(0, len(rows), batch_size):
        cursor.executemany(sql, rows[start : start + batch_size])


def insert_import_log(cursor, file_name, started_at):
    cursor.execute(
        """
        INSERT INTO import_logs (file_name, source_url, imported_rows, status, message, started_at)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (file_name, Config.OWID_CSV_URL, 0, "RUNNING", "正在导入 OWID 数据", started_at),
    )
    return cursor.lastrowid


def finish_import_log(cursor, log_id, imported_rows, status, message):
    cursor.execute(
        """
        UPDATE import_logs
        SET imported_rows = %s, status = %s, message = %s, finished_at = %s
        WHERE id = %s
        """,
        (imported_rows, status, message, datetime.now(), log_id),
    )


def build_dimension_tables(cursor, df):
    # 从 OWID CSV 中提取洲、国家和国家背景信息，构建维度表。
    continent_names = sorted([name for name in df["continent"].dropna().unique() if str(name).strip()])
    upsert_many(
        cursor,
        """
        INSERT INTO continents (name)
        VALUES (%s)
        ON DUPLICATE KEY UPDATE name = VALUES(name)
        """,
        [(name,) for name in continent_names],
    )

    cursor.execute("SELECT id, name FROM continents")
    continent_map = {row["name"]: row["id"] for row in cursor.fetchall()}

    location_rows = []
    profile_rows = []
    location_df = df.sort_values("date").groupby("iso_code", as_index=False).last()
    for row in location_df.to_dict("records"):
        continent_id = continent_map.get(text_or_none(row.get("continent")))
        location_rows.append(
            (
                text_or_none(row.get("iso_code")),
                text_or_none(row.get("location")),
                continent_id,
                number_or_none(row.get("population"), integer=True),
                number_or_none(row.get("population_density")),
                number_or_none(row.get("median_age")),
                number_or_none(row.get("aged_65_older")),
                number_or_none(row.get("aged_70_older")),
                number_or_none(row.get("gdp_per_capita")),
                number_or_none(row.get("life_expectancy")),
                number_or_none(row.get("human_development_index")),
            )
        )

    upsert_many(
        cursor,
        """
        INSERT INTO locations (
          iso_code, location_name, continent_id, population, population_density,
          median_age, aged_65_older, aged_70_older, gdp_per_capita,
          life_expectancy, human_development_index
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          location_name = VALUES(location_name),
          continent_id = VALUES(continent_id),
          population = VALUES(population),
          population_density = VALUES(population_density),
          median_age = VALUES(median_age),
          aged_65_older = VALUES(aged_65_older),
          aged_70_older = VALUES(aged_70_older),
          gdp_per_capita = VALUES(gdp_per_capita),
          life_expectancy = VALUES(life_expectancy),
          human_development_index = VALUES(human_development_index)
        """,
        location_rows,
    )

    cursor.execute("SELECT id, iso_code FROM locations")
    location_map = {row["iso_code"]: row["id"] for row in cursor.fetchall()}

    for row in location_df.to_dict("records"):
        location_id = location_map.get(text_or_none(row.get("iso_code")))
        if not location_id:
            continue
        profile_rows.append(
            (
                location_id,
                number_or_none(row.get("extreme_poverty")),
                number_or_none(row.get("cardiovasc_death_rate")),
                number_or_none(row.get("diabetes_prevalence")),
                number_or_none(row.get("female_smokers")),
                number_or_none(row.get("male_smokers")),
                number_or_none(row.get("handwashing_facilities")),
                number_or_none(row.get("hospital_beds_per_thousand")),
            )
        )

    upsert_many(
        cursor,
        """
        INSERT INTO country_profile (
          location_id, extreme_poverty, cardiovasc_death_rate, diabetes_prevalence,
          female_smokers, male_smokers, handwashing_facilities, hospital_beds_per_thousand
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          extreme_poverty = VALUES(extreme_poverty),
          cardiovasc_death_rate = VALUES(cardiovasc_death_rate),
          diabetes_prevalence = VALUES(diabetes_prevalence),
          female_smokers = VALUES(female_smokers),
          male_smokers = VALUES(male_smokers),
          handwashing_facilities = VALUES(handwashing_facilities),
          hospital_beds_per_thousand = VALUES(hospital_beds_per_thousand)
        """,
        profile_rows,
    )

    return location_map


def build_daily_rows(df, location_map, columns):
    # 按国家、日期展开每日事实表数据，不同事实表复用同一转换逻辑。
    rows = []
    integer_columns = {
        "total_cases",
        "total_deaths",
        "total_vaccinations",
        "people_vaccinated",
        "people_fully_vaccinated",
        "total_boosters",
        "new_vaccinations",
        "new_vaccinations_smoothed",
        "icu_patients",
        "hosp_patients",
        "total_tests",
        "new_tests",
    }
    for row in df.to_dict("records"):
        location_id = location_map.get(text_or_none(row.get("iso_code")))
        if not location_id:
            continue
        rows.append(
            tuple(
                [location_id, clean_value(row.get("date"))]
                + [number_or_none(row.get(column), integer=column in integer_columns) for column in columns]
            )
        )
    return rows


def import_daily_tables(cursor, df, location_map):
    # 将病例、疫苗、医疗检测、政策强度拆入不同事实表，便于多维关联统计。
    case_rows = build_daily_rows(df, location_map, CASE_COLUMNS)
    upsert_many(
        cursor,
        """
        INSERT INTO covid_cases_daily (
          location_id, report_date, total_cases, new_cases, new_cases_smoothed,
          total_deaths, new_deaths, new_deaths_smoothed, total_cases_per_million,
          new_cases_per_million, total_deaths_per_million, new_deaths_per_million,
          reproduction_rate
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          total_cases = VALUES(total_cases),
          new_cases = VALUES(new_cases),
          new_cases_smoothed = VALUES(new_cases_smoothed),
          total_deaths = VALUES(total_deaths),
          new_deaths = VALUES(new_deaths),
          new_deaths_smoothed = VALUES(new_deaths_smoothed),
          total_cases_per_million = VALUES(total_cases_per_million),
          new_cases_per_million = VALUES(new_cases_per_million),
          total_deaths_per_million = VALUES(total_deaths_per_million),
          new_deaths_per_million = VALUES(new_deaths_per_million),
          reproduction_rate = VALUES(reproduction_rate)
        """,
        case_rows,
    )

    vaccination_df = df[df[VACCINATION_COLUMNS].notna().any(axis=1)]
    vaccination_rows = build_daily_rows(vaccination_df, location_map, VACCINATION_COLUMNS)
    upsert_many(
        cursor,
        """
        INSERT INTO vaccination_daily (
          location_id, report_date, total_vaccinations, people_vaccinated,
          people_fully_vaccinated, total_boosters, new_vaccinations,
          new_vaccinations_smoothed, total_vaccinations_per_hundred,
          people_vaccinated_per_hundred, people_fully_vaccinated_per_hundred,
          total_boosters_per_hundred
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          total_vaccinations = VALUES(total_vaccinations),
          people_vaccinated = VALUES(people_vaccinated),
          people_fully_vaccinated = VALUES(people_fully_vaccinated),
          total_boosters = VALUES(total_boosters),
          new_vaccinations = VALUES(new_vaccinations),
          new_vaccinations_smoothed = VALUES(new_vaccinations_smoothed),
          total_vaccinations_per_hundred = VALUES(total_vaccinations_per_hundred),
          people_vaccinated_per_hundred = VALUES(people_vaccinated_per_hundred),
          people_fully_vaccinated_per_hundred = VALUES(people_fully_vaccinated_per_hundred),
          total_boosters_per_hundred = VALUES(total_boosters_per_hundred)
        """,
        vaccination_rows,
    )

    medical_df = df[df[MEDICAL_COLUMNS].notna().any(axis=1)]
    medical_rows = build_daily_rows(medical_df, location_map, MEDICAL_COLUMNS)
    upsert_many(
        cursor,
        """
        INSERT INTO medical_daily (
          location_id, report_date, icu_patients, icu_patients_per_million,
          hosp_patients, hosp_patients_per_million, weekly_icu_admissions,
          weekly_icu_admissions_per_million, weekly_hosp_admissions,
          weekly_hosp_admissions_per_million, total_tests, new_tests,
          positive_rate, tests_per_case
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          icu_patients = VALUES(icu_patients),
          icu_patients_per_million = VALUES(icu_patients_per_million),
          hosp_patients = VALUES(hosp_patients),
          hosp_patients_per_million = VALUES(hosp_patients_per_million),
          weekly_icu_admissions = VALUES(weekly_icu_admissions),
          weekly_icu_admissions_per_million = VALUES(weekly_icu_admissions_per_million),
          weekly_hosp_admissions = VALUES(weekly_hosp_admissions),
          weekly_hosp_admissions_per_million = VALUES(weekly_hosp_admissions_per_million),
          total_tests = VALUES(total_tests),
          new_tests = VALUES(new_tests),
          positive_rate = VALUES(positive_rate),
          tests_per_case = VALUES(tests_per_case)
        """,
        medical_rows,
    )

    policy_df = df[df[POLICY_COLUMNS].notna().any(axis=1)]
    policy_rows = build_daily_rows(policy_df, location_map, POLICY_COLUMNS)
    upsert_many(
        cursor,
        """
        INSERT INTO policy_daily (
          location_id, report_date, stringency_index, reproduction_rate
        )
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          stringency_index = VALUES(stringency_index),
          reproduction_rate = VALUES(reproduction_rate)
        """,
        policy_rows,
    )


def import_raw_data(cursor, df):
    # 保存原始 CSV 行的 JSON 备份，方便追溯字段来源。
    raw_rows = []
    for row in df.to_dict("records"):
        iso_code = text_or_none(row.get("iso_code"))
        report_date = clean_value(row.get("date"))
        if not iso_code or not report_date:
            continue
        raw_dict = {key: clean_value(value) for key, value in row.items()}
        raw_rows.append(
            (
                iso_code,
                text_or_none(row.get("continent")),
                text_or_none(row.get("location")),
                report_date,
                json.dumps(raw_dict, ensure_ascii=False),
            )
        )

    upsert_many(
        cursor,
        """
        INSERT INTO owid_raw_data (iso_code, continent, location, report_date, raw_json)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          continent = VALUES(continent),
          location = VALUES(location),
          raw_json = VALUES(raw_json)
        """,
        raw_rows,
        batch_size=500,
    )


def load_dataframe(csv_path):
    df = pd.read_csv(csv_path)
    df["date"] = pd.to_datetime(df["date"]).dt.date
    for column in set(CASE_COLUMNS + VACCINATION_COLUMNS + MEDICAL_COLUMNS + POLICY_COLUMNS + LOCATION_COLUMNS + PROFILE_COLUMNS):
        if column not in df.columns:
            df[column] = None
    return df


def run_import(csv_path):
    # 一次导入在同一事务中完成，失败时回滚并写入失败日志。
    ensure_database()
    df = load_dataframe(csv_path)
    connection = mysql_connection(database=True)
    started_at = datetime.now()
    log_id = None
    try:
        with connection.cursor() as cursor:
            log_id = insert_import_log(cursor, Path(csv_path).name, started_at)
            location_map = build_dimension_tables(cursor, df)
            import_daily_tables(cursor, df, location_map)
            import_raw_data(cursor, df)
            finish_import_log(cursor, log_id, len(df), "SUCCESS", "导入完成")
        connection.commit()
    except Exception as exc:
        connection.rollback()
        if log_id:
            with connection.cursor() as cursor:
                finish_import_log(cursor, log_id, 0, "FAILED", str(exc))
            connection.commit()
        raise
    finally:
        connection.close()


def parse_args():
    parser = argparse.ArgumentParser(description="导入 OWID COVID-19 CSV 数据到 MySQL")
    parser.add_argument("--csv", help="本地 owid-covid-data.csv 文件路径")
    return parser.parse_args()


def main():
    args = parse_args()
    csv_path = Path(args.csv).expanduser() if args.csv else download_csv()
    run_import(csv_path)
    print(f"导入完成：{csv_path}")


if __name__ == "__main__":
    main()
