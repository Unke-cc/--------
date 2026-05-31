from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT_DIR / "static" / "images"

BG = "#ffffff"
LINE = "#151515"
ENTITY_FILL = "#fff6bd"
REL_FILL = "#fff6bd"
ATTR_FILL = "#ffffff"


def font(size):
    for path in [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
    ]:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size, index=0)
    return ImageFont.load_default()


F_TITLE = font(42)
F_SUB = font(20)
F_ENTITY = font(30)
F_REL = font(27)
F_ATTR = font(23)
F_SMALL = font(20)


def center_text(draw, point, text, font_obj, fill=LINE):
    draw.text(point, text, font=font_obj, fill=fill, anchor="mm")


def box(cx, cy, w, h):
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


def draw_entity(draw, name, cx, cy, w=250, h=90):
    draw.rectangle(box(cx, cy, w, h), fill=ENTITY_FILL, outline=LINE, width=4)
    center_text(draw, (cx, cy), name, F_ENTITY)


def draw_relation(draw, name, cx, cy, w=195, h=116):
    points = [
        (cx, cy - h / 2),
        (cx + w / 2, cy),
        (cx, cy + h / 2),
        (cx - w / 2, cy),
    ]
    draw.polygon(points, fill=REL_FILL, outline=LINE)
    draw.line(points + [points[0]], fill=LINE, width=4)
    center_text(draw, (cx, cy), name, F_REL)


def draw_attr(draw, name, cx, cy, w=190, h=66, pk=False):
    draw.ellipse(box(cx, cy, w, h), fill=ATTR_FILL, outline=LINE, width=4)
    center_text(draw, (cx, cy), name, F_ATTR)
    if pk:
        left, _, right, bottom = draw.textbbox((cx, cy), name, font=F_ATTR, anchor="mm")
        draw.line((left, bottom + 4, right, bottom + 4), fill=LINE, width=3)


def draw_line(draw, start, end, label=None, shift=(0, 0)):
    draw.line((start, end), fill=LINE, width=4)
    if label:
        x = (start[0] + end[0]) / 2 + shift[0]
        y = (start[1] + end[1]) / 2 + shift[1]
        center_text(draw, (x, y), label, F_SMALL)


def connect_attr(draw, entity_point, name, cx, cy, w=190, pk=False):
    draw_line(draw, entity_point, (cx, cy))
    draw_attr(draw, name, cx, cy, w=w, pk=pk)


def draw_title(draw, width, title):
    center_text(draw, (width / 2, 58), title, F_TITLE)
    center_text(draw, (width / 2, 104), "矩形表示实体，菱形表示关系，椭圆表示属性；带下划线的属性为主键。", F_SUB, fill="#555555")


def save_image(image, filename):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / filename
    image.save(path, "PNG")
    print(f"ER 图已生成：{path}")


def draw_user_permission_er():
    width, height = 1800, 980
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw_title(draw, width, "用户与权限 E-R 图")

    draw_entity(draw, "角色", 230, 430, w=230)
    draw_relation(draw, "拥有", 500, 430, w=180)
    draw_entity(draw, "用户", 770, 430, w=230)
    draw_relation(draw, "填写", 1040, 300, w=175)
    draw_entity(draw, "用户资料", 1320, 270, w=270)
    draw_relation(draw, "产生", 1040, 575, w=175)
    draw_entity(draw, "登录日志", 1320, 610, w=270)

    draw_line(draw, (345, 430), (410, 430), "1", (0, -34))
    draw_line(draw, (590, 430), (655, 430), "n", (0, -34))
    draw_line(draw, (885, 395), (950, 330), "1", (-20, -24))
    draw_line(draw, (1128, 292), (1185, 278), "1", (16, -28))
    draw_line(draw, (885, 468), (950, 550), "1", (-20, 24))
    draw_line(draw, (1128, 582), (1185, 602), "n", (18, 28))

    connect_attr(draw, (230, 385), "角色编号", 120, 285, w=190, pk=True)
    connect_attr(draw, (230, 385), "角色名称", 305, 220, w=190)
    connect_attr(draw, (230, 385), "角色说明", 450, 315, w=190)

    connect_attr(draw, (770, 385), "用户编号", 650, 300, w=190, pk=True)
    connect_attr(draw, (770, 385), "用户名", 770, 225, w=170)
    connect_attr(draw, (770, 385), "密码", 930, 300, w=150)
    connect_attr(draw, (770, 475), "状态", 770, 620, w=150)

    connect_attr(draw, (1320, 225), "姓名", 1135, 155, w=150)
    connect_attr(draw, (1320, 225), "部门", 1320, 125, w=150)
    connect_attr(draw, (1320, 225), "负责区域", 1505, 155, w=190)

    connect_attr(draw, (1320, 655), "日志编号", 1140, 765, w=190, pk=True)
    connect_attr(draw, (1320, 655), "登录IP", 1320, 815, w=170)
    connect_attr(draw, (1320, 655), "登录时间", 1505, 765, w=190)

    center_text(draw, (width / 2, 925), "角色 1 : n 用户；用户 1 : 1 用户资料；用户 1 : n 登录日志。", F_SUB, fill="#555555")
    save_image(image, "er_user_permission.png")


def draw_region_source_er():
    width, height = 1700, 1250
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw_title(draw, width, "地区与数据来源 E-R 图")

    draw_entity(draw, "洲", 230, 385, w=220)
    draw_relation(draw, "包含", 500, 385, w=180)
    draw_entity(draw, "国家地区", 770, 385, w=270)
    draw_relation(draw, "具有", 770, 635, w=180)
    draw_entity(draw, "国家背景", 770, 835, w=270)
    draw_entity(draw, "原始数据", 285, 1050, w=250)
    draw_relation(draw, "来源于", 770, 1050, w=190)
    draw_entity(draw, "导入记录", 1255, 1050, w=250)

    draw_line(draw, (340, 385), (410, 385), "1", (0, -34))
    draw_line(draw, (590, 385), (635, 385), "n", (0, -34))
    draw_line(draw, (770, 430), (770, 577), "1", (-34, 0))
    draw_line(draw, (770, 693), (770, 790), "1", (-34, 0))
    draw_line(draw, (410, 1050), (675, 1050), "n", (0, -34))
    draw_line(draw, (865, 1050), (1130, 1050), "1", (0, -34))

    connect_attr(draw, (230, 340), "洲编号", 125, 260, w=170, pk=True)
    connect_attr(draw, (230, 340), "洲名称", 300, 225, w=170)

    connect_attr(draw, (770, 340), "地区编号", 560, 260, w=190, pk=True)
    connect_attr(draw, (770, 340), "ISO代码", 770, 220, w=180)
    connect_attr(draw, (770, 340), "地区名称", 980, 260, w=190)
    connect_attr(draw, (905, 385), "人口", 1080, 500, w=150)

    connect_attr(draw, (770, 880), "贫困率", 560, 930, w=170)
    connect_attr(draw, (770, 880), "病床数", 770, 955, w=170)
    connect_attr(draw, (770, 880), "糖尿病率", 980, 930, w=190)

    connect_attr(draw, (285, 1095), "原始编号", 150, 1170, w=190, pk=True)
    connect_attr(draw, (285, 1095), "原始JSON", 305, 1210, w=190)
    connect_attr(draw, (285, 1095), "报告日期", 465, 1170, w=190)

    connect_attr(draw, (1255, 1095), "导入编号", 1085, 1170, w=190, pk=True)
    connect_attr(draw, (1255, 1095), "文件名", 1255, 1210, w=170)
    connect_attr(draw, (1255, 1095), "导入状态", 1435, 1170, w=190)

    save_image(image, "er_region_source.png")


def draw_daily_stats_er():
    width, height = 2100, 1600
    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw_title(draw, width, "疫情每日统计 E-R 图")

    draw_entity(draw, "国家地区", 960, 760, w=280)
    connect_attr(draw, (960, 715), "地区编号", 760, 640, w=190, pk=True)
    connect_attr(draw, (960, 715), "地区名称", 960, 585, w=190)
    connect_attr(draw, (1100, 760), "人口", 1270, 720, w=150)

    draw_relation(draw, "记录病例", 960, 460, w=210)
    draw_entity(draw, "每日病例", 960, 245, w=260)
    draw_line(draw, (960, 715), (960, 518), "1", (-36, 0))
    draw_line(draw, (960, 402), (960, 290), "n", (36, 0))
    connect_attr(draw, (960, 200), "病例编号", 755, 165, w=190, pk=True)
    connect_attr(draw, (960, 200), "报告日期", 960, 170, w=190)
    connect_attr(draw, (1090, 245), "累计确诊", 1290, 230, w=190)
    connect_attr(draw, (1090, 245), "累计死亡", 1290, 335, w=190)
    connect_attr(draw, (830, 245), "新增确诊", 625, 290, w=190)

    draw_relation(draw, "接种统计", 1380, 600, w=210)
    draw_entity(draw, "疫苗接种", 1730, 500, w=270)
    draw_line(draw, (1100, 730), (1275, 635), "1", (-20, -28))
    draw_line(draw, (1485, 565), (1595, 520), "n", (20, -28))
    connect_attr(draw, (1730, 455), "接种编号", 1560, 350, w=190, pk=True)
    connect_attr(draw, (1730, 455), "至少一针人数", 1810, 355, w=230)
    connect_attr(draw, (1865, 500), "完全接种人数", 1940, 600, w=230)
    connect_attr(draw, (1730, 545), "总接种剂次", 1645, 665, w=210)

    draw_relation(draw, "医疗统计", 1380, 950, w=210)
    draw_entity(draw, "医疗检测", 1730, 1080, w=270)
    draw_line(draw, (1100, 790), (1275, 915), "1", (-20, 28))
    draw_line(draw, (1485, 990), (1595, 1050), "n", (20, 28))
    connect_attr(draw, (1730, 1035), "医疗编号", 1560, 940, w=190, pk=True)
    connect_attr(draw, (1730, 1035), "住院人数", 1740, 900, w=190)
    connect_attr(draw, (1865, 1080), "ICU人数", 1950, 1180, w=180)
    connect_attr(draw, (1730, 1125), "检测总量", 1645, 1245, w=190)
    connect_attr(draw, (1730, 1125), "阳性率", 1815, 1265, w=170)

    draw_relation(draw, "政策记录", 960, 1070, w=210)
    draw_entity(draw, "政策强度", 960, 1300, w=260)
    draw_line(draw, (960, 805), (960, 1012), "1", (-36, 0))
    draw_line(draw, (960, 1128), (960, 1255), "n", (36, 0))
    connect_attr(draw, (960, 1255), "政策编号", 740, 1210, w=190, pk=True)
    connect_attr(draw, (960, 1255), "严格指数", 1185, 1210, w=190)
    connect_attr(draw, (1090, 1300), "传播率", 1280, 1360, w=170)
    connect_attr(draw, (960, 1345), "报告日期", 960, 1435, w=190)

    center_text(draw, (width / 2, 1560), "国家地区 1 : n 每日病例、疫苗接种、医疗检测和政策强度。", F_SUB, fill="#555555")
    save_image(image, "er_daily_stats.png")


def draw():
    draw_user_permission_er()
    draw_region_source_er()
    draw_daily_stats_er()

    # 保留旧文件名，避免文档或说明中已有路径失效。
    legacy = OUTPUT_DIR / "database_er_diagram.png"
    if legacy.exists():
        legacy.unlink()


if __name__ == "__main__":
    draw()
