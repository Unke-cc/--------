from datetime import date, datetime
from decimal import Decimal
from functools import wraps

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from db import execute, fetch_all, fetch_one


app = Flask(__name__)
app.config["SECRET_KEY"] = Config.SECRET_KEY


# 两个角色对应不同分析模块，页面渲染和前端接口加载都以这里为准。
ROLE_MODULES = {
    "public_health_analyst": [
        "overview",
        "trend",
        "continent_distribution",
        "case_ranking",
        "risk_profile",
    ],
    "medical_resource_analyst": [
        "overview",
        "vaccination",
        "medical_policy",
        "risk_profile",
        "import_logs",
    ],
}


def normalize_json(value):
    if isinstance(value, list):
        return [normalize_json(item) for item in value]
    if isinstance(value, dict):
        return {key: normalize_json(item) for key, item in value.items()}
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def ok(data):
    return jsonify({"success": True, "data": normalize_json(data)})


def current_user():
    # 读取当前登录用户、角色和个人资料，用于页面顶部个人信息展示。
    user_id = session.get("user_id")
    if not user_id:
        return None
    return fetch_one(
        """
        SELECT
          u.id,
          u.username,
          r.role_code,
          r.role_name,
          p.real_name,
          p.department,
          p.region_scope,
          p.job_title,
          p.phone,
          p.email
        FROM users u
        JOIN roles r ON r.id = u.role_id
        JOIN user_profiles p ON p.user_id = u.id
        WHERE u.id = %(user_id)s AND u.is_active = 1
        """,
        {"user_id": user_id},
    )


def login_required(view):
    # 页面路由保护：未登录访问首页时跳转到登录页。
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def api_login_required(view):
    # API 路由保护：未登录时返回 401，避免绕过页面直接读取数据。
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"success": False, "message": "请先登录"}), 401
        return view(*args, **kwargs)

    return wrapped


@app.errorhandler(Exception)
def handle_error(error):
    return jsonify({"success": False, "message": str(error)}), 500


@app.route("/")
@login_required
def index():
    user = current_user()
    return render_template(
        "index.html",
        user=user,
        role_modules=ROLE_MODULES.get(user["role_code"], []),
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if session.get("user_id"):
            return redirect(url_for("index"))
        return render_template("login.html", error=None)

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    # 查询登录账号所属角色，同时取出加密后的密码用于校验。
    user = fetch_one(
        """
        SELECT u.id, u.username, u.password_hash, u.is_active, r.role_code
        FROM users u
        JOIN roles r ON r.id = u.role_id
        WHERE u.username = %(username)s
        """,
        {"username": username},
    )
    if not user or not user["is_active"] or not check_password_hash(user["password_hash"], password):
        return render_template("login.html", error="用户名或密码错误")

    session.clear()
    session["user_id"] = user["id"]
    # 记录登录日志，满足系统后续审计和扩展统计需要。
    execute(
        """
        INSERT INTO login_logs (user_id, username, role_code, login_ip, logged_at)
        VALUES (%(user_id)s, %(username)s, %(role_code)s, %(login_ip)s, %(logged_at)s)
        """,
        {
            "user_id": user["id"],
            "username": user["username"],
            "role_code": user["role_code"],
            "login_ip": request.remote_addr,
            "logged_at": datetime.now(),
        },
    )
    return redirect(url_for("index"))


@app.route("/register", methods=["GET", "POST"])
def register():
    # 注册页从 roles 表读取可选角色，注册后写入 users 和 user_profiles。
    roles = fetch_all(
        """
        SELECT id, role_code, role_name
        FROM roles
        ORDER BY id
        """
    )
    if request.method == "GET":
        return render_template("register.html", roles=roles, error=None)

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    role_id = request.form.get("role_id", type=int)
    real_name = request.form.get("real_name", "").strip()
    department = request.form.get("department", "").strip()
    region_scope = request.form.get("region_scope", "").strip()
    job_title = request.form.get("job_title", "").strip()

    if not all([username, password, role_id, real_name, department, region_scope, job_title]):
        return render_template("register.html", roles=roles, error="请填写完整注册信息")
    if len(password) < 6:
        return render_template("register.html", roles=roles, error="密码至少 6 位")
    if fetch_one("SELECT id FROM users WHERE username = %(username)s", {"username": username}):
        return render_template("register.html", roles=roles, error="用户名已存在")

    user_id = execute(
        """
        INSERT INTO users (username, password_hash, role_id, is_active)
        VALUES (%(username)s, %(password_hash)s, %(role_id)s, 1)
        """,
        {
            "username": username,
            "password_hash": generate_password_hash(password),
            "role_id": role_id,
        },
    )
    execute(
        """
        INSERT INTO user_profiles (
          user_id, real_name, department, region_scope, job_title, phone, email
        )
        VALUES (
          %(user_id)s, %(real_name)s, %(department)s, %(region_scope)s,
          %(job_title)s, %(phone)s, %(email)s
        )
        """,
        {
            "user_id": user_id,
            "real_name": real_name,
            "department": department,
            "region_scope": region_scope,
            "job_title": job_title,
            "phone": request.form.get("phone", "").strip() or None,
            "email": request.form.get("email", "").strip() or None,
        },
    )
    session.clear()
    session["user_id"] = user_id
    return redirect(url_for("index"))


@app.get("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.get("/api/session")
@api_login_required
def session_info():
    user = current_user()
    return ok(
        {
            "user": user,
            "modules": ROLE_MODULES.get(user["role_code"], []),
        }
    )


@app.get("/api/filters")
@api_login_required
def filters():
    # 查询筛选项：洲、国家和病例表日期范围，用于前端筛选控件初始化。
    continents = fetch_all(
        """
        SELECT c.id, c.name
        FROM continents c
        ORDER BY c.name
        """
    )
    locations = fetch_all(
        """
        SELECT l.id, l.iso_code, l.location_name, c.name AS continent
        FROM locations l
        LEFT JOIN continents c ON c.id = l.continent_id
        WHERE l.iso_code NOT LIKE 'OWID_%%'
        ORDER BY l.location_name
        """
    )
    date_range = fetch_one(
        """
        SELECT MIN(report_date) AS start_date, MAX(report_date) AS end_date
        FROM covid_cases_daily
        """
    )
    return ok(
        {
            "continents": continents,
            "locations": locations,
            "dateRange": date_range,
        }
    )


@app.get("/api/overview")
@api_login_required
def overview():
    end_date = request.args.get("end_date")
    continent_id = request.args.get("continent_id", type=int)

    date_filter = "AND report_date <= %(end_date)s" if end_date else ""
    continent_filter = "AND l.continent_id = %(continent_id)s" if continent_id else ""
    params = {"end_date": end_date, "continent_id": continent_id}

    # 按国家取指定日期前的最新病例和疫苗记录，再在 Python 中汇总为指标卡。
    latest_rows = fetch_all(
        f"""
        SELECT
          l.id AS location_id,
          l.population,
          latest.total_cases,
          latest.total_deaths,
          latest.people_vaccinated,
          latest.people_fully_vaccinated
        FROM locations l
        JOIN (
          SELECT
            cd.location_id,
            cd.total_cases,
            cd.total_deaths,
            vd.people_vaccinated,
            vd.people_fully_vaccinated
          FROM covid_cases_daily cd
          LEFT JOIN vaccination_daily vd
            ON vd.location_id = cd.location_id
           AND vd.report_date = cd.report_date
          JOIN (
            SELECT location_id, MAX(report_date) AS max_date
            FROM covid_cases_daily
            WHERE 1 = 1 {date_filter}
            GROUP BY location_id
          ) t
            ON t.location_id = cd.location_id
           AND t.max_date = cd.report_date
        ) latest ON latest.location_id = l.id
        WHERE l.iso_code NOT LIKE 'OWID_%%'
          {continent_filter}
        """,
        params,
    )

    total_cases = sum(int(row["total_cases"] or 0) for row in latest_rows)
    total_deaths = sum(int(row["total_deaths"] or 0) for row in latest_rows)
    people_vaccinated = sum(int(row["people_vaccinated"] or 0) for row in latest_rows)
    people_fully_vaccinated = sum(int(row["people_fully_vaccinated"] or 0) for row in latest_rows)
    population = sum(int(row["population"] or 0) for row in latest_rows)
    fatality_rate = round(total_deaths / total_cases * 100, 2) if total_cases else 0
    vaccinated_rate = round(people_vaccinated / population * 100, 2) if population else 0

    return ok(
        {
            "totalCases": total_cases,
            "totalDeaths": total_deaths,
            "peopleVaccinated": people_vaccinated,
            "peopleFullyVaccinated": people_fully_vaccinated,
            "population": population,
            "fatalityRate": fatality_rate,
            "vaccinatedRate": vaccinated_rate,
        }
    )


@app.get("/api/trends/global")
@api_login_required
def global_trends():
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    continent_id = request.args.get("continent_id", type=int)

    where = ["l.iso_code NOT LIKE 'OWID_%%'"]
    params = {}
    if start_date:
        where.append("cd.report_date >= %(start_date)s")
        params["start_date"] = start_date
    if end_date:
        where.append("cd.report_date <= %(end_date)s")
        params["end_date"] = end_date
    if continent_id:
        where.append("l.continent_id = %(continent_id)s")
        params["continent_id"] = continent_id

    # 按日期聚合每日新增确诊和新增死亡，过滤掉完全为 0 的日期，生成折线图。
    rows = fetch_all(
        f"""
        SELECT
          cd.report_date AS date,
          ROUND(SUM(COALESCE(cd.new_cases, 0)), 0) AS new_cases,
          ROUND(SUM(COALESCE(cd.new_deaths, 0)), 0) AS new_deaths
        FROM covid_cases_daily cd
        JOIN locations l ON l.id = cd.location_id
        WHERE {" AND ".join(where)}
        GROUP BY cd.report_date
        HAVING new_cases > 0 OR new_deaths > 0
        ORDER BY cd.report_date
        """,
        params,
    )
    return ok(rows)


@app.get("/api/rankings/cases")
@api_login_required
def case_ranking():
    end_date = request.args.get("end_date")
    continent_id = request.args.get("continent_id", type=int)

    date_filter = "AND report_date <= %(end_date)s" if end_date else ""
    continent_filter = "AND l.continent_id = %(continent_id)s" if continent_id else ""
    params = {"end_date": end_date, "continent_id": continent_id}

    # 查询每个国家指定日期前的最新累计确诊数据，按确诊规模生成 Top10 柱状图。
    rows = fetch_all(
        f"""
        SELECT
          l.location_name,
          c.name AS continent,
          latest.total_cases,
          latest.total_deaths,
          l.population
        FROM locations l
        LEFT JOIN continents c ON c.id = l.continent_id
        JOIN (
          SELECT cd.location_id, cd.total_cases, cd.total_deaths
          FROM covid_cases_daily cd
          JOIN (
            SELECT location_id, MAX(report_date) AS max_date
            FROM covid_cases_daily
            WHERE 1 = 1 {date_filter}
            GROUP BY location_id
          ) t
            ON t.location_id = cd.location_id
           AND t.max_date = cd.report_date
        ) latest ON latest.location_id = l.id
        WHERE l.iso_code NOT LIKE 'OWID_%%'
          {continent_filter}
        ORDER BY latest.total_cases DESC
        LIMIT 10
        """,
        params,
    )
    return ok(rows)


@app.get("/api/map/cases")
@api_login_required
def case_map():
    end_date = request.args.get("end_date")
    continent_id = request.args.get("continent_id", type=int)

    date_filter = "AND report_date <= %(end_date)s" if end_date else ""
    continent_filter = "AND l.continent_id = %(continent_id)s" if continent_id else ""
    params = {"end_date": end_date, "continent_id": continent_id}

    # 世界地图使用国家最新累计确诊作为着色值，并携带死亡数用于悬浮提示。
    rows = fetch_all(
        f"""
        SELECT
          l.location_name AS name,
          c.name AS continent,
          latest.total_cases AS value,
          latest.total_deaths,
          l.population
        FROM locations l
        LEFT JOIN continents c ON c.id = l.continent_id
        JOIN (
          SELECT cd.location_id, cd.total_cases, cd.total_deaths
          FROM covid_cases_daily cd
          JOIN (
            SELECT location_id, MAX(report_date) AS max_date
            FROM covid_cases_daily
            WHERE total_cases IS NOT NULL {date_filter}
            GROUP BY location_id
          ) t
            ON t.location_id = cd.location_id
           AND t.max_date = cd.report_date
        ) latest ON latest.location_id = l.id
        WHERE l.iso_code NOT LIKE 'OWID_%%'
          {continent_filter}
        ORDER BY latest.total_cases DESC
        """,
        params,
    )
    return ok(rows)


@app.get("/api/distribution/continents")
@api_login_required
def continent_distribution():
    end_date = request.args.get("end_date")
    date_filter = "AND report_date <= %(end_date)s" if end_date else ""
    params = {"end_date": end_date}

    # 先取各国家最新累计确诊，再按洲汇总，生成洲际占比饼图。
    rows = fetch_all(
        f"""
        SELECT
          c.name AS name,
          SUM(COALESCE(latest.total_cases, 0)) AS value
        FROM continents c
        JOIN locations l ON l.continent_id = c.id
        JOIN (
          SELECT cd.location_id, cd.total_cases
          FROM covid_cases_daily cd
          JOIN (
            SELECT location_id, MAX(report_date) AS max_date
            FROM covid_cases_daily
            WHERE 1 = 1 {date_filter}
            GROUP BY location_id
          ) t
            ON t.location_id = cd.location_id
           AND t.max_date = cd.report_date
        ) latest ON latest.location_id = l.id
        WHERE l.iso_code NOT LIKE 'OWID_%%'
        GROUP BY c.name
        ORDER BY value DESC
        """,
        params,
    )
    return ok(rows)


@app.get("/api/vaccinations/ranking")
@api_login_required
def vaccination_ranking():
    end_date = request.args.get("end_date")
    continent_id = request.args.get("continent_id", type=int)

    date_filter = "AND report_date <= %(end_date)s" if end_date else ""
    continent_filter = "AND l.continent_id = %(continent_id)s" if continent_id else ""
    params = {"end_date": end_date, "continent_id": continent_id}

    # 查询每个国家最新疫苗接种率，按至少一针接种率排序生成排行图。
    rows = fetch_all(
        f"""
        SELECT
          l.location_name,
          c.name AS continent,
          latest.people_vaccinated_per_hundred,
          latest.people_fully_vaccinated_per_hundred,
          latest.total_vaccinations
        FROM locations l
        LEFT JOIN continents c ON c.id = l.continent_id
        JOIN (
          SELECT vd.location_id,
                 vd.people_vaccinated_per_hundred,
                 vd.people_fully_vaccinated_per_hundred,
                 vd.total_vaccinations
          FROM vaccination_daily vd
          JOIN (
            SELECT location_id, MAX(report_date) AS max_date
            FROM vaccination_daily
            WHERE people_vaccinated_per_hundred IS NOT NULL {date_filter}
            GROUP BY location_id
          ) t
            ON t.location_id = vd.location_id
           AND t.max_date = vd.report_date
        ) latest ON latest.location_id = l.id
        WHERE l.iso_code NOT LIKE 'OWID_%%'
          {continent_filter}
        ORDER BY latest.people_vaccinated_per_hundred DESC
        LIMIT 10
        """,
        params,
    )
    return ok(rows)


@app.get("/api/medical/policy")
@api_login_required
def medical_policy():
    location_id = request.args.get("location_id", type=int)
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    if not location_id:
        # 没有选择国家时，默认取医疗记录最完整的国家，保证折线图有数据。
        top_location = fetch_one(
            """
            SELECT md.location_id
            FROM medical_daily md
            JOIN locations l ON l.id = md.location_id
            WHERE l.iso_code NOT LIKE 'OWID_%%'
            GROUP BY md.location_id
            ORDER BY COUNT(*) DESC
            LIMIT 1
            """
        )
        location_id = top_location["location_id"] if top_location else None

    where = ["md.location_id = %(location_id)s"]
    params = {"location_id": location_id}
    if start_date:
        where.append("md.report_date >= %(start_date)s")
        params["start_date"] = start_date
    if end_date:
        where.append("md.report_date <= %(end_date)s")
        params["end_date"] = end_date

    # 医疗压力表和政策表按国家、日期关联，用于比较住院、阳性率和严格指数。
    rows = fetch_all(
        f"""
        SELECT
          md.report_date AS date,
          md.hosp_patients,
          md.positive_rate,
          pd.stringency_index,
          pd.reproduction_rate
        FROM medical_daily md
        LEFT JOIN policy_daily pd
          ON pd.location_id = md.location_id
         AND pd.report_date = md.report_date
        WHERE {" AND ".join(where)}
        ORDER BY md.report_date
        """,
        params,
    )
    return ok(rows)


@app.get("/api/profile/risk")
@api_login_required
def profile_risk():
    # 国家背景表与病例表关联，观察老龄化、慢病等风险因素和死亡水平的关系。
    rows = fetch_all(
        """
        SELECT
          l.location_name,
          c.name AS continent,
          cp.hospital_beds_per_thousand,
          cp.diabetes_prevalence,
          cp.cardiovasc_death_rate,
          l.aged_65_older,
          latest.total_deaths_per_million
        FROM country_profile cp
        JOIN locations l ON l.id = cp.location_id
        LEFT JOIN continents c ON c.id = l.continent_id
        JOIN (
          SELECT cd.location_id, cd.total_deaths_per_million
          FROM covid_cases_daily cd
          JOIN (
            SELECT location_id, MAX(report_date) AS max_date
            FROM covid_cases_daily
            WHERE total_deaths_per_million IS NOT NULL
            GROUP BY location_id
          ) t
            ON t.location_id = cd.location_id
           AND t.max_date = cd.report_date
        ) latest ON latest.location_id = l.id
        WHERE l.iso_code NOT LIKE 'OWID_%%'
        ORDER BY latest.total_deaths_per_million DESC
        LIMIT 20
        """
    )
    return ok(rows)


@app.get("/api/import-logs")
@api_login_required
def import_logs():
    # 展示最近导入记录，证明 OWID CSV 数据来源和导入结果。
    rows = fetch_all(
        """
        SELECT id, file_name, imported_rows, status, message, started_at, finished_at
        FROM import_logs
        ORDER BY id DESC
        LIMIT 10
        """
    )
    return ok(rows)


if __name__ == "__main__":
    app.run(host=Config.FLASK_HOST, port=Config.FLASK_PORT, debug=True)
