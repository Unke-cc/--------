# 全球 COVID-19 疫情数据分析系统

这是一个用于数据库课程综合实践的 B/S 数据分析可视化系统。系统使用 Flask 提供页面和接口，MySQL 存储 OWID COVID-19 数据，ECharts 展示地图、饼图、柱状图和折线图。

## 已实现功能

- 登录、注册、退出登录
- 2 个角色：公共卫生分析员、医疗资源分析员
- 每个角色预置 3 个演示用户
- 不同用户登录后展示不同个人信息
- 不同角色展示不同数据分析模块
- 全球疫情地图、指标卡、时间轴筛选
- 饼图、柱状图、折线图
- 国家、洲、日期筛选
- 数据导入日志展示

## 默认账号

所有演示账号密码都是 `123456`。

| 角色 | 账号 |
|---|---|
| 公共卫生分析员 | `ph_admin`、`ph_researcher`、`ph_monitor` |
| 医疗资源分析员 | `mr_admin`、`mr_resource`、`mr_policy` |

## 角色功能

| 角色 | 分析模块 |
|---|---|
| 公共卫生分析员 | 全球疫情地图、全球每日新增趋势、各洲确诊占比、累计确诊 Top10 国家、国家风险因素分析 |
| 医疗资源分析员 | 全球疫情地图、疫苗接种率 Top10、医疗压力与政策强度、国家风险因素分析、数据导入记录 |

## 数据库表

| 表名 | 作用 |
|---|---|
| `continents` | 洲信息 |
| `locations` | 国家/地区基础信息 |
| `country_profile` | 国家人口、经济、健康背景 |
| `covid_cases_daily` | 每日确诊和死亡 |
| `vaccination_daily` | 每日疫苗接种 |
| `medical_daily` | 住院、ICU、检测、阳性率 |
| `policy_daily` | 政策严格指数和传播率 |
| `import_logs` | 数据导入记录 |
| `owid_raw_data` | OWID 原始 CSV 行备份 |
| `roles` | 系统角色 |
| `users` | 登录用户 |
| `user_profiles` | 用户个人信息 |
| `login_logs` | 登录日志 |

当前数据库已满足课程要求：表数量超过 5 张，`covid_cases_daily`、`vaccination_daily`、`medical_daily`、`policy_daily`、`owid_raw_data` 均超过 1000 行。

## 运行步骤

1. 安装依赖

```bash
python3 -m pip install -r requirements.txt
```

2. 初始化数据库

```bash
/usr/local/mysql-9.5.0-macos15-arm64/bin/mysql -h127.0.0.1 -P3306 -uroot -phuwenkai < database/schema.sql
```

3. 导入 OWID 数据

```bash
python3 scripts/import_owid_data.py --csv data/owid-covid-data.csv
```

没有本地 CSV 时可以直接下载导入：

```bash
python3 scripts/import_owid_data.py
```

4. 启动系统

```bash
python3 app.py
```

5. 浏览器访问

```text
http://127.0.0.1:8000
```

## 默认数据库配置

- 主机：`127.0.0.1`
- 端口：`3306`
- 用户名：`root`
- 密码：`huwenkai`
- 数据库：`covid_dashboard`

## 验证命令

```bash
PYTHONPYCACHEPREFIX=.pycache python3 -m py_compile app.py config.py db.py scripts/import_owid_data.py
/Users/huwenkai/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node --check static/js/app.js
```

## 录屏建议

录屏时建议按这个顺序演示：

1. 打开登录页，说明两个角色和默认账号。
2. 使用 `ph_admin / 123456` 登录，展示公共卫生分析员页面。
3. 展示地图、趋势折线图、洲别饼图、国家柱状图和风险表。
4. 退出后使用 `mr_admin / 123456` 登录。
5. 展示医疗资源分析员页面，包括疫苗排行、医疗压力与政策强度、导入记录。
6. 打开数据库管理工具，展示 13 张表和主要大表数据量。
7. 简要展示 `database/schema.sql`、`app.py`、`static/js/app.js` 中的核心代码。
