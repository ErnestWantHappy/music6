# ---------- 第一部分：基础配置和数据准备 ----------
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font
from openpyxl.utils import get_column_letter

# 读取原始成绩数据
raw_scores = pd.read_excel('原始成绩表.xlsx')
raw_scores['总分'] = raw_scores[['语文', '数学', '英语', '科学', '社会']].sum(axis=1)

# 学科配置参数
subjects_config = {
    '语文': {'full_mark': 120},
    '数学': {'full_mark': 120},
    '英语': {'full_mark': 120},
    '科学': {'full_mark': 120},
    '社会': {'full_mark': 100},
    '总分': {'full_mark': 580}
}

# 班级列表（包含虚拟的"全部"班级）
classes = ['1班', '2班', '3班', '4班', '5班', '6班', '7班', '8班', '9班', '全部']

# 名次段配置（全局变量）
RANKING_RANGES = {
    '总分': [ (0,10), (10,20), (20,30), (30,60), (60,100), (100,300), (300, float('inf')) ],
    '学科通用': [ (0,10), (10,20), (20,30), (30,60), (60,100), (100,300), (300, float('inf')) ]
}
RANGE_LABELS = [f"{start}-{end}" if end != float('inf') else f"{start}以后"
                for start, end in RANKING_RANGES['总分']]

# ---------- 第二部分：各科统计表生成函数 ----------
def generate_subject_analysis(writer):
    """生成各科统计表原始数据"""
    last_subject_row = 0  # 记录上一个学科的结束行

    for subject_idx, subject in enumerate(['语文', '数学', '英语', '科学', '社会', '总分']):
        config = subjects_config[subject]
        full_mark = config['full_mark']

        # 构建索引行
        index = [
            '最高分', '最低分', '平均分',
            '优秀率（80%-100%）', '良好率（70%-100%）',
            '合格率（60%-100%）', '低分率（0-40%）',
            '优秀人数（80%-100%）', '良好人数（70%-100%）',
            '合格人数（60%-100%）', '低分人数（0-40%）'
        ]

        # 添加分数段统计（总分除外）
        if subject != '总分':
            score_ranges = (
                ['108—120', '96—108', '84—96', '72—84', '60—72', '48—60', '48以下']
                if full_mark == 120 else
                ['80—100', '70—80', '60—70', '50—60', '40—50', '30—40', '30以下']
            )
            index += score_ranges

        # 初始化数据框
        df = pd.DataFrame(index=index, columns=classes)

        # 填充各班级数据
        for class_name in classes:
            # 选择数据源
            data = raw_scores if class_name == '全部' else raw_scores[raw_scores['班级'] == class_name]
            scores = data[subject]
            total = len(scores)

            if total == 0:
                continue  # 跳过空班级

            # 基础统计量
            df.at['最高分', class_name] = round(scores.max(), 1)
            df.at['最低分', class_name] = round(scores.min(), 1)
            avg = round(scores.mean(), 2)
            df.at['平均分', class_name] = avg

            # 计算阈值
            thresholds = {
                'excellent': full_mark * 0.8,
                'good': full_mark * 0.7,
                'pass': full_mark * 0.6,
                'low': full_mark * 0.4
            }

            # 人数统计
            excellent_count = len(scores[scores >= thresholds['excellent']])
            good_count = len(scores[scores >= thresholds['good']])
            pass_count = len(scores[scores >= thresholds['pass']])
            low_count = len(scores[scores < thresholds['low']])

            # 填入人数
            df.at['优秀人数（80%-100%）', class_name] = excellent_count
            df.at['良好人数（70%-100%）', class_name] = good_count
            df.at['合格人数（60%-100%）', class_name] = pass_count
            df.at['低分人数（0-40%）', class_name] = low_count

            # 计算比率
            df.at['优秀率（80%-100%）', class_name] = excellent_count / total if total else 0
            df.at['良好率（70%-100%）', class_name] = good_count / total if total else 0
            df.at['合格率（60%-100%）', class_name] = pass_count / total if total else 0
            df.at['低分率（0-40%）', class_name] = low_count / total if total else 0

            # 分数段统计（非总分）
            if subject != '总分':
                # 定义分数段边界
                if full_mark == 120:
                    ranges = [(108, 120), (96, 108), (84, 96),
                              (72, 84), (60, 72), (48, 60), (0, 48)]
                else:
                    ranges = [(80, 100), (70, 80), (60, 70),
                              (50, 60), (40, 50), (30, 40), (0, 30)]

                # 统计各区间人数
                for i, (low, high) in enumerate(ranges):
                    if i == len(ranges) - 1:  # 最后一个区间特殊处理
                        count = len(scores[scores <= high])
                    else:
                        count = len(scores[(scores > low) & (scores <= high)])

                    df.at[index[11 + i], class_name] = count

        # 添加平均分排名（仅总分）
        if subject == '总分':
            class_avg = {}
            for cls in classes:
                if cls == '全部': continue
                class_data = raw_scores[raw_scores['班级'] == cls]
                class_avg[cls] = round(class_data['总分'].mean(), 2)

            # 排序并生成排名
            sorted_classes = sorted(class_avg.items(), key=lambda x: x[1], reverse=True)
            rank_dict = {cls: i + 1 for i, (cls, _) in enumerate(sorted_classes)}
            rank_dict['全部'] = ''  # 全部行不显示排名

            # 插入新行
            df.loc['平均分排名'] = [rank_dict.get(cls, '') for cls in classes]

        # 确定写入位置
        start_row = subject_idx * (len(df) + 3) if subject != '总分' else last_subject_row + 3
        df.to_excel(writer, sheet_name='各科统计表原始',
                    startrow=start_row, index=True, header=True)

        ws = writer.sheets['各科统计表原始']

        # 设置数字格式（添加以下代码段）
        for row in range(start_row + 2, start_row + 2 + len(df)):  # +2跳过标题行
            indicator = ws.cell(row, 1).value
            for col in range(2, len(classes) + 2):  # 从第2列（B列）开始
                cell = ws.cell(row, col)

                if indicator in ['最高分', '最低分', '平均分']:
                    cell.number_format = '0.0'  # 1位小数
                elif '率' in indicator:
                    cell.number_format = '0.0%'  # 1位小数百分比
                elif '人数' in indicator:
                    cell.number_format = '0'  # 整数

        # 添加学科标题
        ws = writer.sheets['各科统计表原始']
        title_cell = ws.cell(row=start_row + 1, column=1, value=f"{subject}成绩分析")
        title_cell.font = Font(bold=True)

        # 更新最后行位置
        last_subject_row = start_row + len(df) + 3


# ---------- 第三部分：年级排名总表生成函数 ----------
def generate_ranking_sheet(writer):
    """生成全年级成绩排名总表"""
    df = raw_scores.copy()
    subjects = ['语文', '数学', '英语', '科学', '社会']

    # 生成各科排名
    for subject in subjects:
        df[f'{subject}排名'] = df[subject].rank(ascending=False, method='min').astype(int)

    # 生成总分排名
    df['本次排名'] = df['总分'].rank(ascending=False, method='min').astype(int)

    # 构建结果列顺序
    columns = ['班级', '姓名']
    for sub in subjects:
        columns.extend([sub, f'{sub}排名'])
    columns.extend(['总分', '本次排名'])

    # 创建排名表
    ranking_df = df[columns]

    # 写入Excel
    ranking_df.to_excel(writer, sheet_name='年级排名总表', index=False)

    # 设置列宽和格式
    ws = writer.sheets['年级排名总表']
    col_widths = {
        '班级': 8, '姓名': 12,
        '语文': 6, '数学': 6, '英语': 6, '科学': 6, '社会': 6,
        '语文排名': 8, '数学排名': 8, '英语排名': 8, '科学排名': 8, '社会排名': 8,
        '总分': 8, '本次排名': 8
    }

    # 设置列宽
    for col_num, col_name in enumerate(columns, 1):
        col_letter = get_column_letter(col_num)
        ws.column_dimensions[col_letter].width = col_widths.get(col_name, 8)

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


# ---------- 第四部分：班级分段人数统计函数 ----------
THRESHOLD_CONFIG = {'TOP_60': 60, 'TOP_100': 100, 'OVER_300': 300}


# ---------- 新增函数（放在第五部分之前） ----------
def generate_ranking_distribution(writer):
    """生成名次段人数分布表"""
    # 创建数据框框架
    columns = ['班级'] + RANGE_LABELS
    subjects = ['总分', '语文', '数学', '英语', '科学', '社会']

    # 初始化工作表
    df_init = pd.DataFrame(columns=columns)
    df_init.to_excel(writer, sheet_name='名次段人数分布表', index=False)

    # 获取sheet对象
    ws = writer.sheets['名次段人数分布表']
    current_row = 0

    for subject in subjects:
        # 写入标题行
        ws.cell(row=current_row + 1, column=1, value=f'名次段人数分布-{subject}')
        current_row += 1

        # 写入列标题
        for col_idx, col_name in enumerate(columns, 1):
            ws.cell(row=current_row + 1, column=col_idx, value=col_name)
        current_row += 1

        # 计算全年级排名
        ranked_df = raw_scores.copy()
        ranked_df['全级排名'] = ranked_df[subject].rank(ascending=False, method='min').astype(int)

        # 生成各班数据
        for class_name in classes:
            # 获取班级数据
            if class_name == '全部':
                class_data = ranked_df
            else:
                class_data = ranked_df[ranked_df['班级'] == class_name]

            # 统计区间人数
            counts = []
            range_defs = RANKING_RANGES['总分'] if subject == '总分' else RANKING_RANGES['学科通用']

            for start, end in range_defs:
                if end == float('inf'):
                    count = len(class_data[class_data['全级排名'] > start])
                else:
                    count = len(class_data[(class_data['全级排名'] > start) &
                                           (class_data['全级排名'] <= end)])
                counts.append(count)

            # 写入数据行
            ws.cell(row=current_row + 1, column=1, value=class_name)
            for col_idx, count in enumerate(counts, 2):
                ws.cell(row=current_row + 1, column=col_idx, value=count)
            current_row += 1

        # 添加空行分隔
        current_row += 1
def generate_class_ranking_count(writer):
    """生成班级分段人数统计表"""
    # 计算全年级排名
    ranked_df = raw_scores.copy()
    ranked_df['全级排名'] = ranked_df['总分'].rank(ascending=False, method='min').astype(int)

    # 准备结果框架
    class_list = [c for c in classes if c != '全部']
    result_cols = [
        f'前{THRESHOLD_CONFIG["TOP_60"]}名人数（1-{THRESHOLD_CONFIG["TOP_60"]}名）',
        f'前{THRESHOLD_CONFIG["TOP_100"]}名人数（1-{THRESHOLD_CONFIG["TOP_100"]}名）',
        f'{THRESHOLD_CONFIG["OVER_300"]}名之后人数（>{THRESHOLD_CONFIG["OVER_300"]}名）'
    ]
    result_df = pd.DataFrame(index=class_list, columns=result_cols)

    # 填充数据
    for class_name in class_list:
        class_data = ranked_df[ranked_df['班级'] == class_name]

        # 前60名
        result_df.loc[class_name, result_cols[0]] = len(
            class_data[class_data['全级排名'] <= THRESHOLD_CONFIG["TOP_60"]]
        )

        # 前100名
        result_df.loc[class_name, result_cols[1]] = len(
            class_data[class_data['全级排名'] <= THRESHOLD_CONFIG["TOP_100"]]
        )

        # 300名之后
        result_df.loc[class_name, result_cols[2]] = len(
            class_data[class_data['全级排名'] > THRESHOLD_CONFIG["OVER_300"]]
        )

    # 添加总计行
    total_students = len(ranked_df)
    result_df.loc['总计'] = [
        min(result_df.iloc[:, 0].sum(), THRESHOLD_CONFIG["TOP_60"]),
        min(result_df.iloc[:, 1].sum(), THRESHOLD_CONFIG["TOP_100"]),
        max(total_students - len(ranked_df[ranked_df['全级排名'] <= THRESHOLD_CONFIG["OVER_300"]]), 0)
    ]

    # 写入Excel
    result_df.to_excel(writer, sheet_name='班级分段人数', index=True)

    # 设置格式
    ws = writer.sheets['班级分段人数']
    for col in ['A', 'B', 'C', 'D']:
        ws.column_dimensions[col].width = 25


# ---------- 新增函数（放在第五部分之前） ----------



# ---------- 第五部分：班级详细统计表生成函数 ----------
def generate_class_statistics_sheet(filename):
    """生成各班详细对比统计表（最终版）"""
    wb = load_workbook(filename)

    # 删除旧表（如果存在）
    if '各班统计表' in wb.sheetnames:
        del wb['各班统计表']

    ws = wb.create_sheet('各班统计表')

    # 配置参数
    subjects = ['语文', '数学', '英语', '科学', '社会', '总分']
    class_list = [c for c in classes if c != '全部']
    grade_data = raw_scores.copy()  # 全年级数据

    # 定义指标顺序
    indicators = [
        '最高分', '最低分', '平均分',
        '优秀率', '良好率', '合格率', '低分率',
        '优秀人数', '良好人数', '合格人数', '低分人数'
    ]

    current_row = 1  # 当前写入行

    for class_name in class_list:
        # 班级标题行
        ws.cell(current_row, 1, class_name).font = Font(bold=True, size=12)
        current_row += 1

        # 列标题
        headers = []
        for subject in subjects:
            headers.extend([f'{subject}', '年级平均'])
        for col_num, header in enumerate(headers, 1):
            ws.cell(current_row, col_num, header).font = Font(bold=True)

        current_row += 1

        # 准备数据存储
        class_stats = {ind: {} for ind in indicators}
        grade_stats = {ind: {} for ind in indicators}

        # 计算各学科数据
        for subject in subjects:
            # 班级数据
            class_scores = raw_scores[raw_scores['班级'] == class_name][subject]
            # 年级数据
            grade_scores = grade_data[subject]

            # 基础统计
            class_stats['最高分'][subject] = round(class_scores.max(), 1)
            grade_stats['最高分'][subject] = round(grade_scores.max(), 1)

            class_stats['最低分'][subject] = round(class_scores.min(), 1)
            grade_stats['最低分'][subject] = round(grade_scores.min(), 1)

            class_stats['平均分'][subject] = round(class_scores.mean(), 2)
            grade_stats['平均分'][subject] = round(grade_scores.mean(), 2)

            # 计算阈值
            full_mark = 580 if subject == '总分' else (120 if subject != '社会' else 100)
            thresholds = {
                '优秀': full_mark * 0.8,
                '良好': full_mark * 0.7,
                '合格': full_mark * 0.6,
                '低分': full_mark * 0.4
            }

            # 人数统计
            class_total = len(class_scores)
            grade_total = len(grade_scores)

            # 班级人数
            class_counts = {
                '优秀人数': len(class_scores[class_scores >= thresholds['优秀']]),
                '良好人数': len(class_scores[class_scores >= thresholds['良好']]),
                '合格人数': len(class_scores[class_scores >= thresholds['合格']]),
                '低分人数': len(class_scores[class_scores < thresholds['低分']])
            }

            # 年级人数
            grade_counts = {
                '优秀人数': len(grade_scores[grade_scores >= thresholds['优秀']]),
                '良好人数': len(grade_scores[grade_scores >= thresholds['良好']]),
                '合格人数': len(grade_scores[grade_scores >= thresholds['合格']]),
                '低分人数': len(grade_scores[grade_scores < thresholds['低分']])
            }

            # 比率计算
            for rate in ['优秀率', '良好率', '合格率', '低分率']:
                key = rate.replace('率', '人数')
                class_stats[rate][subject] = class_counts[key] / class_total if class_total else 0
                grade_stats[rate][subject] = grade_counts[key] / grade_total if grade_total else 0

            # 人数数据
            for count_type in ['优秀人数', '良好人数', '合格人数', '低分人数']:
                class_stats[count_type][subject] = class_counts[count_type]
                grade_stats[count_type][subject] = grade_counts[count_type]

        # 写入数据行
        for indicator in indicators:
            row_data = []
            for subject in subjects:
                # 班级数据
                row_data.append(class_stats[indicator].get(subject, ''))
                # 年级数据
                row_data.append(grade_stats[indicator].get(subject, ''))

            # 写入单元格
            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(current_row, col_num, value)

                # 设置数字格式
                if isinstance(value, float):
                    if '率' in indicator:
                        cell.number_format = '0.0%'  # 改为1位小数百分比
                    elif indicator in ['最高分', '最低分','平均分']:
                        cell.number_format = '0.0'  # 新增最高/低分格式
                    else:
                        cell.number_format = '0'  # 人数保持整数

            current_row += 1

        # 添加空行分隔
        current_row += 1

    # 设置列宽
    for col in range(1, len(subjects) * 2 + 1):
        ws.column_dimensions[get_column_letter(col)].width = 12

    wb.save(filename)


# ---------- 第六部分：主执行流程 ----------
# 创建主分析表
with pd.ExcelWriter('成绩分析表2.xlsx') as writer:
    generate_subject_analysis(writer)  # 各科统计表
    generate_ranking_sheet(writer)  # 年级排名总表
    generate_class_ranking_count(writer)  # 班级分段人数
    generate_ranking_distribution(writer)  # 名次段

# 生成需要特殊格式的班级对比表
generate_class_statistics_sheet('成绩分析表2.xlsx')


# ---------- 第七部分：最终格式调整 ----------
def apply_final_formatting(filename):
    """统一设置所有工作表的格式"""
    wb = load_workbook(filename)

    # 各科统计表格式
    if '各科统计表原始' in wb.sheetnames:
        ws = wb['各科统计表原始']
        # 设置标题格式
        for row in ws.iter_rows(min_row=1):
            if row[0].value and '成绩分析' in str(row[0].value):
                row[0].font = Font(bold=True, size=12)
        # 设置列宽
        for col in range(2, ws.max_column + 1):
            ws.column_dimensions[get_column_letter(col)].width = 10

    # 班级统计表格式
    if '各班统计表' in wb.sheetnames:
        ws = wb['各班统计表']
        # 设置交替颜色
        for row in range(1, ws.max_row + 1):
            if row % 13 == 1:  # 班级标题行
                for cell in ws[row]:
                    cell.fill = PatternFill("solid", fgColor="D3D3D3")

    wb.save(filename)


# 应用最终格式
apply_final_formatting('成绩分析表2.xlsx')