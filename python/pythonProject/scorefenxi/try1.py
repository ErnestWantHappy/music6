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

generate_ranking_sheet(raw_scores, '成绩分析表2.xlsx')