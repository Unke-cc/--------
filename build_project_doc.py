from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT_DIR = Path(__file__).resolve().parent
OUTPUT = ROOT_DIR / "全球COVID-19疫情数据分析系统项目说明文档.docx"


def set_run_font(run, size=11, bold=False, color=None):
    run.font.name = "Calibri"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def add_paragraph(doc, text="", size=11, bold=False, color=None):
    paragraph = doc.add_paragraph()
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)
    paragraph.paragraph_format.space_after = Pt(6)
    paragraph.paragraph_format.line_spacing = 1.15
    return paragraph


def add_heading(doc, text, level=1):
    paragraph = doc.add_heading(level=level)
    paragraph.clear()
    run = paragraph.add_run(text)
    if level == 1:
        set_run_font(run, size=16, bold=True, color="168A8F")
        paragraph.paragraph_format.space_before = Pt(14)
        paragraph.paragraph_format.space_after = Pt(8)
    elif level == 2:
        set_run_font(run, size=13, bold=True, color="1D3340")
        paragraph.paragraph_format.space_before = Pt(10)
        paragraph.paragraph_format.space_after = Pt(6)
    else:
        set_run_font(run, size=12, bold=True, color="4C83B6")
        paragraph.paragraph_format.space_before = Pt(8)
        paragraph.paragraph_format.space_after = Pt(4)
    return paragraph


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text, bold=False, fill=None, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.alignment = align
    run = paragraph.add_run(str(text))
    set_run_font(run, size=10.5, bold=bold)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    if fill:
        shade_cell(cell, fill)


def set_table_widths(table, widths):
    for row in table.rows:
        for idx, width in enumerate(widths):
            cell = row.cells[idx]
            cell.width = Inches(width)
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.first_child_found_in("w:tcW")
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:w"), str(int(width * 1440)))
            tc_w.set(qn("w:type"), "dxa")


def add_table_caption(doc, caption):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(4)
    run = paragraph.add_run(caption)
    set_run_font(run, size=10.5, bold=True, color="1D3340")
    return paragraph


def add_table(doc, caption, headers, rows, widths, alignments=None):
    add_table_caption(doc, caption)
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    alignments = alignments or [WD_ALIGN_PARAGRAPH.LEFT] * len(headers)
    for index, header in enumerate(headers):
        set_cell_text(table.rows[0].cells[index], header, bold=True, fill="E8F2F6", align=WD_ALIGN_PARAGRAPH.CENTER)
    for row_data in rows:
        row = table.add_row()
        for index, value in enumerate(row_data):
            set_cell_text(row.cells[index], value, align=alignments[index])
    set_table_widths(table, widths)
    doc.add_paragraph()
    return table


def add_bullet(doc, text):
    paragraph = doc.add_paragraph(style="List Bullet")
    run = paragraph.add_run(text)
    set_run_font(run, size=11)
    paragraph.paragraph_format.space_after = Pt(4)


def add_sql_block(doc, sql):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(8)
    run = paragraph.add_run(sql)
    run.font.name = "Consolas"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    run.font.size = Pt(8.5)
    return paragraph


def add_image_placeholder(doc, figure_no, title, note="请在此处插入系统截图", image_path=None):
    if image_path and Path(image_path).exists():
        image_paragraph = doc.add_paragraph()
        image_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        image_paragraph.paragraph_format.space_before = Pt(6)
        image_paragraph.paragraph_format.space_after = Pt(4)
        run = image_paragraph.add_run()
        run.add_picture(str(image_path), width=Inches(6.5))
    else:
        placeholder = doc.add_paragraph()
        placeholder.alignment = WD_ALIGN_PARAGRAPH.CENTER
        placeholder.paragraph_format.space_before = Pt(6)
        placeholder.paragraph_format.space_after = Pt(2)
        run = placeholder.add_run(f"【图片占位：图 {figure_no} {title}】")
        set_run_font(run, size=11, bold=True, color="667B86")

        note_paragraph = doc.add_paragraph()
        note_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        note_paragraph.paragraph_format.space_after = Pt(4)
        note_run = note_paragraph.add_run(f"（{note}）")
        set_run_font(note_run, size=10, color="667B86")

    caption = doc.add_paragraph()
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_after = Pt(8)
    caption_run = caption.add_run(f"图 {figure_no} {title}")
    set_run_font(caption_run, size=10.5, bold=True, color="1D3340")
    return caption


def build_document():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.9)
    section.bottom_margin = Inches(0.9)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    normal.font.size = Pt(11)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("全球 COVID-19 疫情数据分析系统\n项目说明文档")
    set_run_font(run, size=22, bold=True, color="1D3340")
    title.paragraph_format.space_after = Pt(16)

    add_table(
        doc,
        "表 1-1 项目基本信息表",
        ["项目项", "内容"],
        [
            ("项目名称", "全球 COVID-19 疫情数据分析系统"),
            ("系统类型", "数据库课程综合实践数据分析可视化系统"),
            ("数据来源", "Our World in Data COVID-19 数据集 owid-covid-data.csv"),
            ("架构形式", "B/S 结构，浏览器访问，Flask 后端连接 MySQL"),
            ("说明", "本文档按照数据库综合实践项目说明文档模板编写"),
        ],
        [1.5, 5.0],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
    )

    add_heading(doc, "1 项目概述", 1)
    add_paragraph(
        doc,
        "本系统面向全球 COVID-19 疫情数据分析场景，使用 OWID 公开数据集，将 CSV 数据导入 MySQL 后，"
        "围绕全球、洲、国家、日期、确诊、死亡、疫苗接种、医疗压力和政策强度等维度进行统计分析。"
        "系统通过登录功能区分公共卫生分析员和医疗资源分析员，不同角色登录后看到不同的数据分析模块和个人基本信息。",
    )
    add_paragraph(
        doc,
        "项目重点体现数据库课程综合实践要求：完成关系数据库设计、数据导入、数据清洗、多表关联查询、统计分析、"
        "角色登录、图表展示和项目文档说明。系统包含饼图、柱状图、折线图和世界地图，能够在浏览器中运行。",
    )

    add_heading(doc, "2 开发环境与技术栈", 1)
    add_table(
        doc,
        "表 2-1 开发环境与技术栈表",
        ["项目", "说明"],
        [
            ("开发语言", "Python、HTML、CSS、JavaScript"),
            ("后端框架", "Flask，负责登录注册、页面路由和数据接口"),
            ("数据库", "MySQL，存储用户角色、用户资料、疫情事实表和维度表"),
            ("前端图表", "ECharts，绘制世界地图、折线图、柱状图、饼图"),
            ("数据处理", "pandas，读取 OWID CSV 并批量写入 MySQL"),
            ("架构模式", "B/S 结构，浏览器访问前端页面，后端接口查询 MySQL 数据"),
            ("开发工具", "macOS、Python 3、MySQL 9.5、浏览器调试工具"),
        ],
        [1.5, 5.0],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
    )

    add_heading(doc, "3 系统功能模块设计", 1)
    add_heading(doc, "3.1 注册登录模块", 2)
    add_paragraph(
        doc,
        "系统支持注册、登录和退出登录。登录后根据用户所属角色展示不同的数据分析模块。"
        "用户资料从 user_profiles 表读取，页面顶部展示姓名、角色、部门、负责区域和岗位信息。",
    )
    add_table(
        doc,
        "表 3-1 系统角色与默认账号表",
        ["角色", "默认账号", "展示重点"],
        [
            ("公共卫生分析员", "ph_admin、ph_researcher、ph_monitor", "全球疫情趋势、洲际分布、确诊排行、风险因素"),
            ("医疗资源分析员", "mr_admin、mr_resource、mr_policy", "疫苗接种、医疗压力、政策强度、导入记录"),
        ],
        [1.5, 2.2, 2.8],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
    )
    add_image_placeholder(doc, "3-1", "登录页面截图", "展示登录页、默认账号说明和登录表单")
    add_image_placeholder(doc, "3-2", "注册页面截图", "展示注册表单、角色选择和用户信息填写")

    add_heading(doc, "3.2 数据可视化模块", 2)
    add_paragraph(
        doc,
        "系统首页包含世界地图、核心指标卡、时间轴、筛选控件和角色数据分析模块。"
        "不同角色下方模块会自动补位，避免因角色功能不同出现空白区域。",
    )
    add_table(
        doc,
        "表 3-2 数据可视化模块说明表",
        ["图表名称", "类型", "展示内容", "主要数据表"],
        [
            ("全球疫情空间分布", "地图", "按国家展示累计确诊规模", "locations、covid_cases_daily"),
            ("全球每日新增趋势", "折线图", "按日期展示新增确诊和新增死亡", "covid_cases_daily、locations"),
            ("各洲确诊占比", "饼图", "展示各洲累计确诊占比", "continents、locations、covid_cases_daily"),
            ("累计确诊 Top10", "柱状图", "展示累计确诊最高的国家", "locations、continents、covid_cases_daily"),
            ("疫苗接种率 Top10", "柱状图", "展示至少一针接种率排行", "vaccination_daily、locations"),
            ("医疗压力与政策强度", "折线图", "展示住院人数、阳性率、严格指数", "medical_daily、policy_daily"),
            ("国家风险因素分析", "表格", "展示老龄化、糖尿病率和死亡水平", "country_profile、locations、covid_cases_daily"),
        ],
        [1.4, 0.8, 2.2, 2.1],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.LEFT],
    )
    add_image_placeholder(doc, "3-3", "系统首页整体截图", "展示世界地图、指标卡、时间轴和筛选区域")

    add_heading(doc, "3.3 公共卫生分析员功能", 2)
    add_image_placeholder(doc, "3-4", "公共卫生分析员登录后页面截图", "使用 ph_admin 账号登录后的整体页面")
    add_heading(doc, "3.3.1 全球每日新增趋势分析", 3)
    add_paragraph(doc, "功能介绍：按日期统计全球或指定洲的新增确诊和新增死亡，使用折线图展示疫情变化趋势。")
    add_paragraph(doc, "功能界面：公共卫生分析员页面中的“全球每日新增趋势”模块。")
    add_image_placeholder(doc, "3-5", "全球每日新增趋势折线图截图")
    add_paragraph(doc, "数据来源：covid_cases_daily 与 locations 表关联查询。")
    add_sql_block(
        doc,
        "SELECT cd.report_date AS date,\n"
        "       ROUND(SUM(COALESCE(cd.new_cases, 0)), 0) AS new_cases,\n"
        "       ROUND(SUM(COALESCE(cd.new_deaths, 0)), 0) AS new_deaths\n"
        "FROM covid_cases_daily cd\n"
        "JOIN locations l ON l.id = cd.location_id\n"
        "WHERE l.iso_code NOT LIKE 'OWID_%'\n"
        "GROUP BY cd.report_date\n"
        "HAVING new_cases > 0 OR new_deaths > 0\n"
        "ORDER BY cd.report_date;",
    )

    add_heading(doc, "3.3.2 各洲确诊占比分析", 3)
    add_paragraph(doc, "功能介绍：统计各洲累计确诊总量，并用饼图展示不同洲的占比。")
    add_paragraph(doc, "功能界面：公共卫生分析员页面中的“各洲确诊占比”模块。")
    add_image_placeholder(doc, "3-6", "各洲确诊占比饼图截图")
    add_paragraph(doc, "数据来源：continents、locations、covid_cases_daily 三表关联。")
    add_sql_block(
        doc,
        "SELECT c.name AS name,\n"
        "       SUM(COALESCE(latest.total_cases, 0)) AS value\n"
        "FROM continents c\n"
        "JOIN locations l ON l.continent_id = c.id\n"
        "JOIN latest_cases latest ON latest.location_id = l.id\n"
        "GROUP BY c.name\n"
        "ORDER BY value DESC;",
    )

    add_heading(doc, "3.3.3 国家确诊排行分析", 3)
    add_paragraph(doc, "功能介绍：查询累计确诊最高的前 10 个国家，用柱状图对比不同国家疫情规模。")
    add_paragraph(doc, "功能界面：公共卫生分析员页面中的“累计确诊 Top10 国家”模块。")
    add_image_placeholder(doc, "3-7", "累计确诊 Top10 柱状图截图")
    add_paragraph(doc, "数据来源：locations、continents、covid_cases_daily 三表关联。")

    add_heading(doc, "3.4 医疗资源分析员功能", 2)
    add_image_placeholder(doc, "3-8", "医疗资源分析员登录后页面截图", "使用 mr_admin 账号登录后的整体页面")
    add_heading(doc, "3.4.1 疫苗接种率排行", 3)
    add_paragraph(doc, "功能介绍：统计各国家最新至少一针接种率，生成 Top10 柱状图。")
    add_paragraph(doc, "功能界面：医疗资源分析员页面中的“疫苗接种率 Top10”模块。")
    add_image_placeholder(doc, "3-9", "疫苗接种率 Top10 柱状图截图")
    add_paragraph(doc, "数据来源：vaccination_daily、locations、continents 三表关联。")
    add_sql_block(
        doc,
        "SELECT l.location_name,\n"
        "       latest.people_vaccinated_per_hundred\n"
        "FROM locations l\n"
        "JOIN latest_vaccination latest ON latest.location_id = l.id\n"
        "WHERE l.iso_code NOT LIKE 'OWID_%'\n"
        "ORDER BY latest.people_vaccinated_per_hundred DESC\n"
        "LIMIT 10;",
    )

    add_heading(doc, "3.4.2 医疗压力与政策强度分析", 3)
    add_paragraph(doc, "功能介绍：按日期展示住院人数、阳性率和政策严格指数，辅助观察医疗压力和政策响应关系。")
    add_paragraph(doc, "功能界面：医疗资源分析员页面中的“医疗压力与政策强度”模块。")
    add_image_placeholder(doc, "3-10", "医疗压力与政策强度折线图截图")
    add_paragraph(doc, "数据来源：medical_daily 与 policy_daily 按国家和日期关联。")
    add_sql_block(
        doc,
        "SELECT md.report_date AS date,\n"
        "       md.hosp_patients,\n"
        "       md.positive_rate,\n"
        "       pd.stringency_index\n"
        "FROM medical_daily md\n"
        "LEFT JOIN policy_daily pd\n"
        "  ON pd.location_id = md.location_id\n"
        " AND pd.report_date = md.report_date\n"
        "WHERE md.location_id = ?\n"
        "ORDER BY md.report_date;",
    )

    add_heading(doc, "3.4.3 数据导入记录分析", 3)
    add_paragraph(doc, "功能介绍：展示最近的 OWID CSV 导入结果，包括文件名、导入行数、导入状态和时间。")
    add_paragraph(doc, "功能界面：医疗资源分析员页面中的“数据导入记录”模块。")
    add_image_placeholder(doc, "3-11", "数据导入记录表格截图")
    add_paragraph(doc, "数据来源：import_logs 表。")

    add_heading(doc, "4 数据库设计", 1)
    add_paragraph(
        doc,
        "数据库共 13 张表，包含角色用户表、国家维度表、每日事实表、导入日志表和原始数据备份表。"
        "主要事实表通过 location_id 与 locations 表关联，locations 表通过 continent_id 与 continents 表关联。",
    )
    add_image_placeholder(
        doc,
        "4-1",
        "用户与权限 E-R 图",
        "展示 roles、users、user_profiles 和 login_logs 之间的关系",
        ROOT_DIR / "static" / "images" / "er_user_permission.png",
    )
    add_image_placeholder(
        doc,
        "4-2",
        "地区与数据来源 E-R 图",
        "展示 continents、locations、country_profile、owid_raw_data 和 import_logs 之间的关系",
        ROOT_DIR / "static" / "images" / "er_region_source.png",
    )
    add_image_placeholder(
        doc,
        "4-3",
        "疫情每日统计 E-R 图",
        "展示 locations 与每日病例、疫苗、医疗检测、政策强度事实表之间的关系",
        ROOT_DIR / "static" / "images" / "er_daily_stats.png",
    )
    add_table(
        doc,
        "表 4-1 数据库表结构与数据量说明表",
        ["表名", "数据量", "说明"],
        [
            ("continents", "6", "洲维度表"),
            ("locations", "255", "国家和地区维度表"),
            ("country_profile", "255", "国家背景信息表"),
            ("covid_cases_daily", "410869", "每日病例事实表"),
            ("vaccination_daily", "187095", "每日疫苗事实表"),
            ("medical_daily", "113813", "每日医疗检测事实表"),
            ("policy_daily", "210181", "每日政策强度事实表"),
            ("owid_raw_data", "365458", "原始数据备份表"),
            ("roles", "2", "角色表"),
            ("users", "6", "用户表"),
            ("user_profiles", "6", "用户资料表"),
            ("login_logs", "动态增长", "登录日志表"),
            ("import_logs", "1", "导入记录表"),
        ],
        [1.8, 1.1, 3.6],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
    )
    add_paragraph(doc, "E-R 关系说明：")
    add_bullet(doc, "roles 1 对多 users，users 1 对 1 user_profiles，users 1 对多 login_logs。")
    add_bullet(doc, "continents 1 对多 locations，locations 1 对多 covid_cases_daily、vaccination_daily、medical_daily、policy_daily。")
    add_bullet(doc, "locations 1 对 1 country_profile，owid_raw_data 用于保存原始 CSV 行。")

    add_heading(doc, "5 系统创新与拓展设计", 1)
    add_heading(doc, "5.1 功能创新性", 2)
    add_bullet(doc, "按公共卫生和医疗资源两个角色拆分分析需求，不同账号看到不同模块。")
    add_bullet(doc, "使用世界地图和时间轴联动展示疫情空间分布和时间变化。")
    add_bullet(doc, "保留 OWID 原始数据 JSON，方便追溯数据来源。")
    add_bullet(doc, "下方模块采用自动补位布局，不同角色页面不会出现空白模块位。")

    add_heading(doc, "5.2 可扩展性", 2)
    add_bullet(doc, "可以继续新增角色，并在 ROLE_MODULES 中配置不同模块。")
    add_bullet(doc, "用户、角色、个人信息、登录日志拆表存储，便于后续扩展权限和审计。")
    add_bullet(doc, "疫情事实表按主题拆分，后续可接入新的公共卫生数据源。")
    add_bullet(doc, "数据库外键约束保证基础数据一致性。")

    add_heading(doc, "6 代码结构说明", 1)
    add_image_placeholder(doc, "6-1", "项目代码目录截图", "展示 app.py、templates、static、database、scripts 等目录结构")
    add_table(
        doc,
        "表 6-1 项目代码结构说明表",
        ["文件", "行数", "作用"],
        [
            ("app.py", "约 634", "Flask 路由、登录注册、角色会话、数据接口"),
            ("static/js/app.js", "约 621", "ECharts 初始化、图表渲染、筛选和时间轴交互"),
            ("static/css/style.css", "约 771", "页面、登录页和自适应模块布局样式"),
            ("templates/index.html", "约 239", "登录后的角色数据分析页面"),
            ("templates/login.html", "约 49", "登录页面"),
            ("templates/register.html", "约 69", "注册页面"),
            ("scripts/import_owid_data.py", "约 496", "CSV 下载、清洗、导入 MySQL"),
            ("database/schema.sql", "约 271", "建表、外键、默认角色和用户"),
            ("README.md", "约 118", "运行、账号、验证和录屏说明"),
        ],
        [2.1, 0.9, 3.5],
        [WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT],
    )

    add_heading(doc, "7 项目总结", 1)
    add_paragraph(
        doc,
        "本项目已完成课程文档中的主要要求：B/S 结构、MySQL 数据库、至少两个角色、登录注册、每类角色 3 个用户、"
        "不同角色不同分析模块、饼图、柱状图、折线图、多表关联查询、超过 1000 行的大数据表和可运行系统。"
    )
    add_paragraph(
        doc,
        "开发过程中主要问题是 OWID 原始 CSV 数据量较大、字段多且存在空值。解决方式是先用 pandas 清洗数据，"
        "再拆分成维度表和事实表，并使用批量 upsert 提高导入稳定性。前端方面通过角色模块配置解决了不同用户页面差异和模块补位问题。",
    )

    doc.save(OUTPUT)


if __name__ == "__main__":
    build_document()
    print(f"文档已生成：{OUTPUT}")
