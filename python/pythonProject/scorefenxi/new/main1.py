from openpyxl import load_workbook

# 准备测试数据（循环结构）
data = {
    "grade": "初一",
    "classes": [
        {"class_name": "1班", "avg_score": 85.3, "max_score": 98, "rank": 2},
        {"class_name": "2班", "avg_score": 82.1, "max_score": 95, "rank": 3},
        {"class_name": "3班", "avg_score": 88.9, "max_score": 99, "rank": 1}
    ]
}

# 加载模板文件
wb = load_workbook("成绩模板.xlsx")
ws = wb.active

# 填充年级信息（直接定位单元格）
ws["A2"] = data["grade"]  # A2 单元格写入年级

# 循环填充班级数据（从第 3 行开始）
start_row = 3
for idx, class_data in enumerate(data["classes"]):
    row = start_row + idx
    ws[f"B{row}"] = class_data["class_name"]
    ws[f"C{row}"] = class_data["avg_score"]
    ws[f"D{row}"] = class_data["max_score"]
    ws[f"E{row}"] = class_data["rank"]

# 保存结果
wb.save("最终成绩单.xlsx")