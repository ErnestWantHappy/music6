import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter

# 读取原始成绩表
raw_scores = pd.read_excel('原始成绩表.xlsx')
raw_scores['总分'] = raw_scores[['语文', '数学', '英语', '科学', '社会']].sum(axis=1)

subjects_config = {
    '语文': {'full_mark': 120},
    '数学': {'full_mark': 120},
    '英语': {'full_mark': 120},
    '科学': {'full_mark': 120},
    '社会': {'full_mark': 100},
    '总分': {'full_mark': 580}
}

classes = ['1班', '2班', '3班', '4班', '5班', '6班', '7班', '8班', '9班', '全部']

with pd.ExcelWriter('成绩分析表2.xlsx') as writer:
    last_subject_row = 0
    #各科统计表
    for subject in ['语文', '数学', '英语', '科学', '社会', '总分']:
        config = subjects_config[subject]
        full_mark = config['full_mark']

        index = [
            '最高分', '最低分', '平均分', '优秀率（80%-100%）', '良好率（70%-100%）',
            '合格率（60%-100%）', '低分率（0-40%）', '优秀人数（80%-100%）',
            '良好人数（70%-100%）', '合格人数（60%-100%）', '低分人数（0-40%）'
        ]
        if subject != '总分':
            index += (['108—120', '96—108', '84—96', '72—84', '60—72', '48—60', '48以下']
                      if full_mark == 120 else
                      ['80—100', '70—80', '60—70', '50—60', '40—50', '30—40', '30以下'])

        df = pd.DataFrame(index=index, columns=classes)

        for class_name in classes:
            data = raw_scores if class_name == '全部' else raw_scores[raw_scores['班级'] == class_name]
            scores = data[subject]
            total = len(scores)

            if total == 0:
                continue

            df.at['最高分', class_name] = round(scores.max(), 1)
            df.at['最低分', class_name] = round(scores.min(), 1)
            df.at['平均分', class_name] = avg = round(scores.mean(), 2)

            thresholds = {
                'excellent': full_mark * 0.8,
                'good': full_mark * 0.7,
                'pass': full_mark * 0.6,
                'low': full_mark * 0.4
            }

            df.at['优秀人数（80%-100%）', class_name] = len(scores[scores >= thresholds['excellent']])
            df.at['良好人数（70%-100%）', class_name] = len(scores[scores >= thresholds['good']])
            df.at['合格人数（60%-100%）', class_name] = len(scores[scores >= thresholds['pass']])
            df.at['低分人数（0-40%）', class_name] = len(scores[scores < thresholds['low']])

            df.at['优秀率（80%-100%）', class_name] = df.at['优秀人数（80%-100%）', class_name] / total
            df.at['良好率（70%-100%）', class_name] = df.at['良好人数（70%-100%）', class_name] / total
            df.at['合格率（60%-100%）', class_name] = df.at['合格人数（60%-100%）', class_name] / total
            df.at['低分率（0-40%）', class_name] = df.at['低分人数（0-40%）', class_name] / total

            if subject != '总分':
                score_ranges = [(108, 120), (96, 108), (84, 96), (72, 84), (60, 72), (48, 60),
                                (0, 48)] if full_mark == 120 else \
                    [(80, 100), (70, 80), (60, 70), (50, 60), (40, 50), (30, 40), (0, 30)]
                for i, (low, high) in enumerate(score_ranges):
                    count = len(scores[scores <= high]) if i == len(score_ranges) - 1 else \
                        len(scores[(scores > low) & (scores <= high)])
                    df.at[index[11 + i], class_name] = count

        # 添加平均分排名（仅总分）
        if subject == '总分':
            class_avg = {}
            for cls in classes:
                if cls == '全部': continue
                class_data = raw_scores[raw_scores['班级'] == cls]
                class_avg[cls] = round(class_data['总分'].mean(), 2)

            sorted_classes = sorted(class_avg.items(), key=lambda x: x[1], reverse=True)
            rank_dict = {cls: i + 1 for i, (cls, _) in enumerate(sorted_classes)}
            rank_dict['全部'] = ''

            # 关键修改：使用DataFrame的索引
            df.loc['平均分排名'] = [rank_dict.get(cls, '') for cls in classes]

        # 定位写入位置
        if subject == '总分':
            start_row = last_subject_row + 3
        else:
            start_row = list(subjects_config.keys()).index(subject) * (len(df) + 3)
            last_subject_row = start_row + len(df) + 3

        df.to_excel(writer, sheet_name='各科统计表原始', startrow=start_row, index=True, header=True)

        ws = writer.sheets['各科统计表原始']
        ws.cell(row=start_row + 1, column=1, value=f"{subject}成绩分析")

    # 新增两个工作表的生成
    generate_ranking_sheet(raw_scores, writer)
    generate_class_ranking_count(raw_scores, writer)
# 格式调整
wb = load_workbook('成绩分析表2.xlsx')
ws = wb['各科统计表原始']

for row in ws.iter_rows(min_row=2):
    title_cell = ws.cell(row=row[0].row, column=1)
    if not title_cell.value:
        continue

    title = title_cell.value
    for cell in row:
        if cell.column == 1 or cell.value is None:
            continue

        if isinstance(title, str):
            if '率' in title:
                cell.number_format = '0.0%'
            elif title in ['最高分', '最低分']:
                cell.number_format = '0.0'
            elif title == '平均分':
                cell.number_format = '0.00'
            elif title == '平均分排名':
                cell.number_format = '0'
            else:
                cell.number_format = '0'

wb.save('成绩分析表2.xlsx')


# 在原有代码基础上添加以下内容

def generate_ranking_sheet(raw_scores, filename):
    """生成全年级成绩排名总表（修正版）"""
    df = raw_scores.copy()
    subjects = ['语文', '数学', '英语', '科学', '社会']

    # 计算各科全年级排名（修改关键点）
    for subject in subjects:
        rank_col = f'{subject}排名'
        # 移除groupby，直接计算全年级排名
        df[rank_col] = df[subject].rank(ascending=False, method='min').astype(int)

    # 计算总分全年级排名（保持不变）
    df['本次排名'] = df['总分'].rank(ascending=False, method='min').astype(int)

    # 构造结果表列顺序
    result_cols = ['班级', '姓名']
    for subject in subjects:
        result_cols.extend([subject, f'{subject}排名'])
    result_cols.extend(['总分', '本次排名'])

    # 验证列是否存在
    missing_cols = [col for col in result_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"缺失必要列：{missing_cols}")

    ranking_df = df[result_cols]

    # 写入Excel（使用覆盖模式）
    with pd.ExcelWriter(filename, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
        ranking_df.to_excel(writer, sheet_name='年级排名总表', index=False)

    # 设置表格格式
    wb = load_workbook(filename)
    ws = wb['年级排名总表']

    # 调整列宽
    width_config = {
        '班级': 8, '姓名': 12,
        '语文': 8, '数学': 8, '英语': 8, '科学': 8, '社会': 8,
        '语文排名': 10, '数学排名': 10, '英语排名': 10, '科学排名': 10, '社会排名': 10,
        '总分': 10, '本次排名': 10
    }

    for col in range(1, ws.max_column + 1):
        header = ws.cell(1, col).value
        col_letter = get_column_letter(col)
        ws.column_dimensions[col_letter].width = width_config.get(header, 10)

    # 设置数字格式
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            header = ws.cell(1, cell.column).value
            if '排名' in str(header):
                cell.number_format = '0'
            elif header in subjects:
                cell.number_format = '0'
            elif header == '总分':
                cell.number_format = '0'

    wb.save(filename)

#generate_ranking_sheet(raw_scores, '成绩分析表2.xlsx')



#各班排名人数比较
# 全局配置（在文件顶部定义）
THRESHOLD_CONFIG = {
    'TOP_60': 60,
    'TOP_100': 100,
    'OVER_300': 300
}


def generate_class_ranking_count(raw_scores, filename):
    """生成班级分段人数统计表（可配置阈值版）"""
    # 从配置读取阈值
    T = THRESHOLD_CONFIG

    # 计算全年级排名
    ranked_df = raw_scores.copy()
    ranked_df['全级排名'] = ranked_df['总分'].rank(ascending=False, method='min').astype(int)

    # 创建结果表框架
    class_list = [c for c in classes if c != '全部']
    result_df = pd.DataFrame(
        index=class_list,
        columns=[
            f'前{T["TOP_60"]}名人数（1-{T["TOP_60"]}名）',
            f'前{T["TOP_100"]}名人数（1-{T["TOP_100"]}名）',
            f'{T["OVER_300"]}名之后人数（>{T["OVER_300"]}名）'
        ]
    )

    # 统计各班级数据
    for class_name in class_list:
        class_data = ranked_df[ranked_df['班级'] == class_name]

        # 前60名（1-60）
        result_df.loc[class_name, result_df.columns[0]] = len(
            class_data[class_data['全级排名'] <= T["TOP_60"]]
        )

        # 前100名（1-100）
        result_df.loc[class_name, result_df.columns[1]] = len(
            class_data[class_data['全级排名'] <= T["TOP_100"]]
        )

        # 300名之后（>300）
        result_df.loc[class_name, result_df.columns[2]] = len(
            class_data[class_data['全级排名'] > T["OVER_300"]]
        )

    # 添加自动计算的总计行
    total_students = len(ranked_df)
    result_df.loc['总计'] = [
        min(result_df.iloc[:, 0].sum(), T["TOP_60"]),  # 前60名最多不超过阈值
        min(result_df.iloc[:, 1].sum(), T["TOP_100"]),  # 前100名同理
        max(total_students - len(ranked_df[ranked_df['全级排名'] <= T["OVER_300"]]), 0)
    ]

    # 写入新工作表
    with pd.ExcelWriter(filename, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
        result_df.to_excel(writer, sheet_name='班级分段人数', index=True)


# 调用方式保持不变
#generate_class_ranking_count(raw_scores, '成绩分析表2.xlsx')


# 各班统计表
def generate_class_statistics_sheet(raw_scores, filename):
    """生成严格格式要求的各班统计表"""
    from openpyxl import Workbook
    from openpyxl.utils.dataframe import dataframe_to_rows

    # 初始化配置
    subjects = ['语文', '数学', '英语', '科学', '社会', '总分']
    class_list = [c for c in raw_scores['班级'].unique() if c != '全部']
    grade_df = raw_scores.copy()  # 全年级数据

    # 创建新工作簿
    wb = Workbook()
    ws = wb.active
    ws.title = "各班统计表"

    # 定义指标顺序
    indicators = [
        '最高分', '最低分', '平均分',
        '优秀率', '良好率', '合格率', '低分率',
        '优秀人数', '良好人数', '合格人数', '低分人数'
    ]

    current_row = 1  # 当前写入行

    for class_name in class_list:
        # 写入班级名称行
        ws.cell(row=current_row, column=1, value=class_name)
        current_row += 1

        # 写入列头
        headers = [
            '语文', '年级语文', '数学', '年级数学', '英语', '年级英语',
            '科学', '年级科学', '社会', '年级社会', '总分', '年级总分'
        ]
        for col, header in enumerate(headers, start=1):
            ws.cell(row=current_row, column=col, value=header)
        current_row += 1

        # 准备数据存储结构
        class_data = {indicator: {} for indicator in indicators}
        grade_data = {indicator: {} for indicator in indicators}

        # 计算各科目数据
        for subject in subjects:
            # 班级数据
            class_scores = raw_scores[raw_scores['班级'] == class_name][subject]
            # 年级数据
            grade_scores = grade_df[subject]

            # 基础指标
            class_data['最高分'][subject] = round(class_scores.max(), 1)
            grade_data['最高分'][subject] = round(grade_scores.max(), 1)

            class_data['最低分'][subject] = round(class_scores.min(), 1)
            grade_data['最低分'][subject] = round(grade_scores.min(), 1)

            class_data['平均分'][subject] = round(class_scores.mean(), 2)
            grade_data['平均分'][subject] = round(grade_scores.mean(), 2)

            # 阈值计算
            full_mark = 580 if subject == '总分' else (120 if subject != '社会' else 100)
            thresholds = {
                '优秀': full_mark * 0.8,
                '良好': full_mark * 0.7,
                '合格': full_mark * 0.6,
                '低分': full_mark * 0.4
            }

            # 人数统计
            class_counts = {
                '优秀人数': len(class_scores[class_scores >= thresholds['优秀']]),
                '良好人数': len(class_scores[class_scores >= thresholds['良好']]),
                '合格人数': len(class_scores[class_scores >= thresholds['合格']]),
                '低分人数': len(class_scores[class_scores < thresholds['低分']])
            }

            grade_counts = {
                '优秀人数': len(grade_scores[grade_scores >= thresholds['优秀']]),
                '良好人数': len(grade_scores[grade_scores >= thresholds['良好']]),
                '合格人数': len(grade_scores[grade_scores >= thresholds['合格']]),
                '低分人数': len(grade_scores[grade_scores < thresholds['低分']])
            }

            # 比率计算
            total_class = len(class_scores)
            total_grade = len(grade_scores)

            for rate_type in ['优秀率', '良好率', '合格率', '低分率']:
                class_key = rate_type.replace('率', '人数')
                grade_key = rate_type.replace('率', '人数')

                class_data[rate_type][subject] = class_counts[class_key] / total_class if total_class else 0
                grade_data[rate_type][subject] = grade_counts[grade_key] / total_grade if total_grade else 0

            # 人数数据
            for count_type in ['优秀人数', '良好人数', '合格人数', '低分人数']:
                class_data[count_type][subject] = class_counts[count_type]
                grade_data[count_type][subject] = grade_counts[count_type]

        # 写入指标行
        for indicator in indicators:
            row_data = []
            for subject in subjects:
                row_data.append(class_data[indicator].get(subject, ''))
                row_data.append(grade_data[indicator].get(subject, ''))

            # 写入Excel
            for col, value in enumerate(row_data, start=1):
                if isinstance(value, float):
                    if '率' in indicator:
                        ws.cell(current_row, col, value).number_format = '0.00%'
                    else:
                        ws.cell(current_row, col, value).number_format = '0.00' if '平均' in indicator else '0'
                else:
                    ws.cell(current_row, col, value)
            current_row += 1

        # 添加空行分隔
        current_row += 1

    # 保存文件
    wb.save(filename)


# 调用示例（在所有其他分析完成后）
#generate_class_statistics_sheet(raw_scores, '成绩分析表2.xlsx')

