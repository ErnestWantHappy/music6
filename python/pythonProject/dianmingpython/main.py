from flask import Flask, jsonify, abort
from flask_cors import CORS
import pandas as pd
import os

app = Flask(__name__)
app.json.ensure_ascii = False #禁用ascii编码，直接输出中文
CORS(app)

# 年级映射表（关键修改点）
GRADE_MAPPING = {
# 新增小学部分
    'grade1': {'name': '小一', 'file': 'xiaoyi.xlsx'},
    'grade2': {'name': '小二', 'file': 'xiaoer.xlsx'},
    'grade3': {'name': '小三', 'file': 'xiaosan.xlsx'},
    'grade4': {'name': '小四', 'file': 'xiaosi.xlsx'},
    'grade5': {'name': '小五', 'file': 'xiaowu.xlsx'},
    'grade6': {'name': '小六', 'file': 'xiaoliu.xlsx'},
    'grade7': {'name': '初一', 'file': 'chuyi.xlsx'},
    'grade8': {'name': '初二', 'file': 'chuer.xlsx'},
    'grade9': {'name': '初三', 'file': 'chusan.xlsx'}
}


def load_grade_data(grade_id):
    """加载年级数据（包含错误处理）"""
    grade_info = GRADE_MAPPING.get(grade_id)
    if not grade_info:
        abort(404, description="Grade not found")

    try:
        df = pd.read_excel(grade_info['file'])

        # 添加数据校验
        if '班级' not in df.columns or '姓名' not in df.columns:
            abort(500, description="Excel文件格式错误，必须包含'班级'和'姓名'列")

        # 使用原始字符串处理正则表达式
        df['class_id'] = 'class' + df['班级'].str.extract(r'(\d+)', expand=False)

        # 处理空值情况
        if df['class_id'].isnull().any():
            invalid_classes = df[df['class_id'].isnull()]['班级'].unique()
            abort(500, description=f"班级格式错误: {invalid_classes}")

        return df.groupby('class_id')['姓名'].apply(list).to_dict()

    except FileNotFoundError:
        abort(500, description="数据文件不存在")
    except Exception as e:
        abort(500, description=f"数据处理错误: {str(e)}")


@app.route('/api/grades')
def get_grades():
    """获取年级列表（返回英文标识）"""
    return jsonify(list(GRADE_MAPPING.keys()))


@app.route('/api/classes/<grade_id>')
def get_classes(grade_id):
    """获取班级列表（使用英文年级ID）"""
    class_data = load_grade_data(grade_id)
    return jsonify(list(class_data.keys()))


@app.route('/api/students/<grade_id>/<class_id>')
def get_students(grade_id, class_id):
    """获取学生名单（使用英文ID）"""
    class_data = load_grade_data(grade_id)
    students = class_data.get(class_id)
    if not students:
        abort(404, description="班级不存在")
    return jsonify(students)


if __name__ == '__main__':
    app.run(host='0.0.0.0',port=8001, debug=True)