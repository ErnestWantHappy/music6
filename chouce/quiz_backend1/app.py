import io
import random # 确保 random 已导入
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from flask import Response, send_from_directory # 确保 Response 和 send_from_directory 被导入
from flask import Flask, request, jsonify
from flask_cors import CORS
import pymysql # 使用 PyMySQL
import json
import logging # 引入日志模块
import os # 引入 os 模块

# --- Flask 应用初始化 ---
# 假设您的前端构建后的文件在名为 'dist' 的文件夹中，
# 并且这个 'dist' 文件夹与 app.py 在同一级别。
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DIST_DIR = os.path.join(BASE_DIR, 'dist')

app = Flask(__name__, static_folder=DIST_DIR, static_url_path='')
# app = Flask(__name__)
CORS(app)

# 配置日志记录
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- 数据库配置 ---
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',        # 你的MySQL用户名
    'password': 'root',    # 你的MySQL密码
    'database': 'student_quiz_db',
    'port': 3306,
    'cursorclass': pymysql.cursors.DictCursor
}

# --- 辅助函数：获取数据库连接 ---
def get_db_connection():
    try:
        conn = pymysql.connect(**DB_CONFIG)
        return conn
    except pymysql.Error as err:
        logging.error(f"（数据库连接）数据库连接失败 (PyMySQL): {err}")
        return None
    except Exception as e:
        logging.error(f"（数据库连接）数据库连接时发生意外错误 (PyMySQL): {e}")
        return None

# --- 辅助函数：从账号解析年级和班级 ---
def parse_account_info(account_number):
    """
    从学生账号解析年级和班级信息。
    返回: (grade, class_id) 或 (None, None) 如果解析失败。
    班级ID是两位数字符串，例如 '04'。
    """
    if not isinstance(account_number, str) or len(account_number) != 10: # 假设账号固定10位
        return None, None

    year_prefix = account_number[:4]
    school_id_part = account_number[4:6]
    class_id_part = account_number[6:8] # 班级号在第7、8位

    current_academic_year_start = 2024 # 假设2024年9月是当前学年的开始
    grade = None

    if school_id_part == '71': # 小学
        try:
            enrollment_year = int(year_prefix)
            grade = (current_academic_year_start - enrollment_year) + 3
            if grade < 3: grade = 3
            if grade > 6: grade = 6
        except ValueError:
            return None, None
    elif school_id_part == '72': # 初中
        if year_prefix == '2024': grade = 7
        elif year_prefix == '2023': grade = 8
        else:
            return None, None # 未知初中入学年份规则
    else:
        return None, None # 未知学校ID

    return grade, class_id_part


# --- API 端点 ---
@app.route('/login', methods=['POST'])
def login():
    logging.info(f"--- API [/login]：接收到POST请求 ---")
    data = request.get_json()
    account_number = data.get('accountNumber')

    if not account_number:
        return jsonify({"error": "请输入账号"}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "数据库服务暂时不可用"}), 503
    
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT AccountNumber, StudentName, Grade FROM Students WHERE AccountNumber = %s", (account_number,))
        student = cursor.fetchone()

        if not student:
            logging.warning(f"--- API [/login]：账号未找到: {account_number}")
            return jsonify({"error": "账号不存在"}), 404
        
        student_name = student['StudentName']
        grade = student['Grade']
        if grade is None:
            parsed_grade, _ = parse_account_info(account_number)
            if parsed_grade is None:
                logging.error(f"--- API [/login]：无法从账号 {account_number} 解析年级，且数据库中也未存储年级。")
                return jsonify({"error": "无法确定学生年级"}), 400
            grade = parsed_grade
        
        logging.info(f"--- API [/login]：学生已找到: {student_name}({account_number}), 年级={grade}")
        
        cursor.execute("SELECT * FROM StudentCurrentQuizState WHERE AccountNumber = %s", (account_number,))
        current_state = cursor.fetchone()
        
        question_set_ids = []
        set_type = ''
        current_question_index = 0

        if current_state and current_state['CurrentQuestionIndex'] < len(json.loads(current_state['CurrentQuestionSet'])):
            question_set_ids = json.loads(current_state['CurrentQuestionSet'])
            set_type = current_state['SetType']
            current_question_index = current_state['CurrentQuestionIndex']
            logging.info(f"--- API [/login]：用户 {account_number} 找到进行中的会话: 类型={set_type}, 索引={current_question_index}")
        else:
            logging.info(f"--- API [/login]：用户 {account_number} 无进行中会话或会话已完成，确定新题目集...")
            cursor.execute("SELECT QuestionID_in_GradeTable FROM StudentWrongAnswers WHERE AccountNumber = %s AND Grade = %s", (account_number, grade))
            wrong_answers = cursor.fetchall()

            if wrong_answers:
                question_set_ids = [item['QuestionID_in_GradeTable'] for item in wrong_answers]
                set_type = 'WRONG'
            else:
                if not (3 <= grade <= 8):
                     logging.error(f"--- API [/login]：用户 {account_number} 无效的年级: {grade}")
                     return jsonify({"error": "无效的年级"}), 400
                grade_question_table = f"Grade{grade}_Questions"
                cursor.execute(f"SELECT QuestionID FROM {grade_question_table}")
                all_grade_questions = cursor.fetchall()
                question_set_ids = [item['QuestionID'] for item in all_grade_questions]
                set_type = 'ALL'
            
            if question_set_ids:
                random.shuffle(question_set_ids)
                logging.info(f"--- API [/login]：用户 {account_number} 获取题目集 (已随机排序). 类型={set_type}, 数量={len(question_set_ids)}")
            else:
                logging.info(f"--- API [/login]：用户 {account_number} 没有可分配的题目.")

            current_question_index = 0
            cursor.execute("""
                INSERT INTO StudentCurrentQuizState (AccountNumber, Grade, SetType, CurrentQuestionSet, CurrentQuestionIndex)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE Grade = VALUES(Grade), SetType = VALUES(SetType), CurrentQuestionSet = VALUES(CurrentQuestionSet), CurrentQuestionIndex = VALUES(CurrentQuestionIndex)
            """, (account_number, grade, set_type, json.dumps(question_set_ids), current_question_index))
            conn.commit()
            
            if not question_set_ids:
                 return jsonify({"studentName": student_name, "grade": grade, "message": "太棒了！当前没有需要练习的题目。"}), 200

        if not question_set_ids or current_question_index >= len(question_set_ids):
            logging.info(f"--- API [/login]：用户 {account_number} 题目集完成或为空（在获取题目详情前检查）。")
            return jsonify({"studentName": student_name, "grade": grade, "message": "题目集已完成或为空。"}), 200

        current_question_id = question_set_ids[current_question_index]
        grade_question_table = f"Grade{grade}_Questions"
        cursor.execute(f"SELECT QuestionID, QuestionText, OptionA, OptionB, OptionC, OptionD FROM {grade_question_table} WHERE QuestionID = %s", (current_question_id,))
        question_details = cursor.fetchone()

        if not question_details:
            logging.error(f"--- API [/login]：错误：无法从表 {grade_question_table} 中获取题目ID {current_question_id} 的详情，用户 {account_number}")
            return jsonify({"error": "无法获取题目详情，请联系管理员"}), 500
            
        return jsonify({
            "studentName": student_name,
            "grade": grade,
            "question": question_details,
            "currentQuestionIndex": current_question_index,
            "totalQuestionsInSet": len(question_set_ids),
            "setType": set_type
        })

    except pymysql.Error as err:
        logging.error(f"!!! API [/login]：数据库错误: {err}，用户: {account_number}")
        return jsonify({"error": "服务器内部错误 (数据库操作失败)"}), 500
    except Exception as e:
        logging.error(f"!!! API [/login]：意外错误: {e}，用户: {account_number}", exc_info=True)
        return jsonify({"error": "服务器内部错误 (未知错误)"}), 500
    finally:
        if conn and conn.open:
            cursor.close()
            conn.close()

@app.route('/answer', methods=['POST'])
def submit_answer():
    logging.info(f"--- API [/answer]：接收到POST请求 ---")
    data = request.get_json()
    account_number = data.get('accountNumber')
    question_id_in_grade_table = data.get('questionId') 
    submitted_answer = data.get('answer')

    if not all([account_number, question_id_in_grade_table is not None, submitted_answer]):
        return jsonify({"error": "缺少必要信息"}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "数据库服务暂时不可用"}), 503
    
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT * FROM StudentCurrentQuizState WHERE AccountNumber = %s", (account_number,))
        current_state = cursor.fetchone()

        if not current_state:
            logging.warning(f"--- API [/answer]：未找到答题状态，账号: {account_number}")
            return jsonify({"error": "未找到答题状态，请重新登录"}), 404

        grade = current_state['Grade']
        set_type = current_state['SetType']
        question_set_ids = json.loads(current_state['CurrentQuestionSet'])
        current_question_index = current_state['CurrentQuestionIndex']

        if current_question_index >= len(question_set_ids) or question_set_ids[current_question_index] != question_id_in_grade_table:
            logging.warning(f"--- API [/answer]：错误：提交的题目ID {question_id_in_grade_table} 与当前进度不符，用户 {account_number}")
            return jsonify({"error": "提交的题目与当前进度不符"}), 400
        
        grade_question_table = f"Grade{grade}_Questions"
        cursor.execute(f"SELECT CorrectAnswer FROM {grade_question_table} WHERE QuestionID = %s", (question_id_in_grade_table,))
        question_data = cursor.fetchone()

        if not question_data:
            logging.error(f"--- API [/answer]：错误：找不到题目信息，题目ID: {question_id_in_grade_table}，用户 {account_number}")
            return jsonify({"error": "找不到题目信息，请联系管理员"}), 404
        
        correct_answer = question_data['CorrectAnswer']
        is_correct = (submitted_answer.upper() == correct_answer.upper())
        logging.info(f"--- API [/answer]：用户 {account_number} 提交答案: {submitted_answer} (题目ID: {question_id_in_grade_table}), 正确答案: {correct_answer}, 是否正确: {is_correct}")

        if is_correct:
            if set_type == 'WRONG':
                logging.info(f"--- API [/answer]：用户 {account_number} 答对错题，从错题本移除: 题目ID {question_id_in_grade_table}")
                cursor.execute("DELETE FROM StudentWrongAnswers WHERE AccountNumber = %s AND Grade = %s AND QuestionID_in_GradeTable = %s", (account_number, grade, question_id_in_grade_table))
                conn.commit()
        else:
            if set_type == 'ALL':
                logging.info(f"--- API [/answer]：用户 {account_number} 答错题目，加入错题本: 题目ID {question_id_in_grade_table}")
                cursor.execute("INSERT IGNORE INTO StudentWrongAnswers (AccountNumber, Grade, QuestionID_in_GradeTable) VALUES (%s, %s, %s)", (account_number, grade, question_id_in_grade_table))
                conn.commit()
        
        current_question_index += 1
        cursor.execute("UPDATE StudentCurrentQuizState SET CurrentQuestionIndex = %s WHERE AccountNumber = %s", (current_question_index, account_number))
        conn.commit()

        response_data = {"isCorrect": is_correct, "correctAnswer": correct_answer}

        if current_question_index >= len(question_set_ids):
            response_data["isSetComplete"] = True
            logging.info(f"--- API [/answer]：用户 {account_number} 题目集已完成，年级 {grade}, 类型 {set_type}")
        else:
            response_data["isSetComplete"] = False
            next_question_id = question_set_ids[current_question_index]
            cursor.execute(f"SELECT QuestionID, QuestionText, OptionA, OptionB, OptionC, OptionD FROM {grade_question_table} WHERE QuestionID = %s", (next_question_id,))
            next_question_details = cursor.fetchone()
            if not next_question_details:
                 logging.error(f"--- API [/answer]：错误：找不到下一题信息，题目ID: {next_question_id}，用户 {account_number}")
                 response_data["isSetComplete"] = True 
            else:
                response_data["nextQuestion"] = next_question_details
        
        return jsonify(response_data)

    except pymysql.Error as err:
        logging.error(f"!!! API [/answer]：数据库错误: {err}，用户 {account_number}", exc_info=True)
        if conn and conn.open: conn.rollback()
        return jsonify({"error": "服务器内部错误 (数据库操作失败)"}), 500
    except Exception as e:
        logging.error(f"!!! API [/answer]：意外错误: {e}，用户 {account_number}", exc_info=True)
        if conn and conn.open: conn.rollback()
        return jsonify({"error": "服务器内部错误 (未知错误)"}), 500
    finally:
        if conn and conn.open:
            cursor.close()
            conn.close()


# --- 管理员错题报告接口 (JSON，支持筛选) ---
@app.route('/admin/error_report', methods=['GET'])
def admin_error_report_json():
    filter_grade = request.args.get('grade', type=int)
    filter_class_id = request.args.get('class_id', type=str)

    logging.info(f"--- API [/admin/error_report] (JSON)：接收到GET请求，筛选条件: 年级={filter_grade}, 班级={filter_class_id} ---")
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "数据库服务暂时不可用"}), 503

    cursor = conn.cursor()
    try:
        query = """
            SELECT 
                swa.AccountNumber, 
                s.StudentName, 
                s.Grade, 
                SUBSTRING(s.AccountNumber, 7, 2) AS ClassID,
                COUNT(swa.QuestionID_in_GradeTable) as UnresolvedErrorCount
            FROM StudentWrongAnswers swa
            JOIN Students s ON swa.AccountNumber = s.AccountNumber
        """
        conditions = []
        params = []
        
        if filter_grade is not None:
            conditions.append("s.Grade = %s")
            params.append(filter_grade)
        
        if filter_class_id is not None and len(filter_class_id) == 2 and filter_class_id.isdigit():
            conditions.append("SUBSTRING(s.AccountNumber, 7, 2) = %s")
            params.append(filter_class_id)
        elif filter_class_id is not None:
            logging.warning(f"--- API [/admin/error_report]：提供的班级ID '{filter_class_id}' 格式无效，已忽略。")

        if conditions:
            query += " WHERE " + " AND ".join(conditions)
            
        query += """
            GROUP BY swa.AccountNumber, s.StudentName, s.Grade, ClassID
            ORDER BY s.Grade, ClassID, UnresolvedErrorCount DESC;
        """
        
        logging.debug(f"--- API [/admin/error_report] 执行查询: {query} 参数: {params}")
        cursor.execute(query, tuple(params))
        report = cursor.fetchall()
        return jsonify(report)

    except pymysql.Error as err:
        logging.error(f"!!! API [/admin/error_report] (JSON)：数据库错误: {err}", exc_info=True)
        return jsonify({"error": "服务器内部错误 (数据库操作失败)"}), 500
    except Exception as e:
        logging.error(f"!!! API [/admin/error_report] (JSON)：意外错误: {e}", exc_info=True)
        return jsonify({"error": "服务器内部错误 (未知错误)"}), 500
    finally:
        if conn and conn.open:
            cursor.close()
            conn.close()

# --- 导出 Excel 接口 (支持筛选) ---
@app.route('/admin/export_error_report_excel', methods=['GET'])
def admin_export_error_report_excel():
    logging.info(f"--- API [/admin/export_error_report_excel]：接收到GET请求，准备导出Excel ---")
    
    filter_grade = request.args.get('grade', type=int)
    filter_class_id = request.args.get('class_id', type=str)

    conn = get_db_connection()
    if not conn:
        return jsonify({"error": "数据库服务暂时不可用，无法导出"}), 503

    cursor = conn.cursor()
    try:
        query = """
            SELECT 
                swa.AccountNumber, 
                s.StudentName, 
                s.Grade,
                SUBSTRING(s.AccountNumber, 7, 2) AS ClassID,
                COUNT(swa.QuestionID_in_GradeTable) as UnresolvedErrorCount
            FROM StudentWrongAnswers swa
            JOIN Students s ON swa.AccountNumber = s.AccountNumber
        """
        conditions = []
        params = []
        if filter_grade is not None:
            conditions.append("s.Grade = %s")
            params.append(filter_grade)
        if filter_class_id is not None and len(filter_class_id) == 2 and filter_class_id.isdigit():
            conditions.append("SUBSTRING(s.AccountNumber, 7, 2) = %s")
            params.append(filter_class_id)
        elif filter_class_id is not None:
            logging.warning(f"--- API [/admin/export_error_report_excel]：提供的班级ID '{filter_class_id}' 格式无效，已忽略。")

        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += """
            GROUP BY swa.AccountNumber, s.StudentName, s.Grade, ClassID
            ORDER BY s.Grade, ClassID, UnresolvedErrorCount DESC;
        """
        logging.debug(f"--- API [/admin/export_error_report_excel] 执行查询: {query} 参数: {params}")
        cursor.execute(query, tuple(params))
        report_data = cursor.fetchall()

        wb = Workbook()
        ws = wb.active
        ws.title = "未完成错题报告"
        headers = ["学生账号", "学生姓名", "年级", "班级", "未完成错题数"]
        ws.append(headers)

        for i, header_title in enumerate(headers):
            column_letter = get_column_letter(i + 1)
            current_width = len(header_title) * 2.2 + 2 # 基础宽度，给中文字符更多空间
            if column_letter == 'A': # 学生账号列可以窄一些
                current_width = len(header_title) * 1.5 + 2
            ws.column_dimensions[column_letter].width = current_width


        if report_data:
            for row_data in report_data:
                # 确保所有数据都转换为字符串，防止 openpyxl 处理数字等类型时出错
                ws.append([
                    str(row_data.get('AccountNumber', '')),
                    str(row_data.get('StudentName', '')),
                    str(row_data.get('Grade', '')),
                    str(row_data.get('ClassID', '')),
                    str(row_data.get('UnresolvedErrorCount', ''))
                ])
                # 动态调整列宽
                # 账号列
                acc_num_len = len(str(row_data.get('AccountNumber', ''))) * 1.2
                if acc_num_len > ws.column_dimensions['A'].width:
                     ws.column_dimensions['A'].width = acc_num_len
                # 姓名列
                name_len = len(str(row_data.get('StudentName', ''))) * 2.2 # 中文宽度
                if name_len > ws.column_dimensions['B'].width:
                     ws.column_dimensions['B'].width = name_len


        excel_stream = io.BytesIO()
        wb.save(excel_stream)
        excel_stream.seek(0)

        return Response(
            excel_stream,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            headers={'Content-Disposition': 'attachment;filename=error_report.xlsx'}
        )

    except pymysql.Error as err:
        logging.error(f"!!! API [/admin/export_error_report_excel]：数据库错误: {err}", exc_info=True)
        return jsonify({"error": "导出时发生数据库错误"}), 500
    except Exception as e:
        logging.error(f"!!! API [/admin/export_error_report_excel]：意外错误: {e}", exc_info=True)
        return jsonify({"error": "导出时发生未知错误"}), 500
    finally:
        if conn and conn.open:
            cursor.close()
            conn.close()
            logging.info(f"--- API [/admin/export_error_report_excel]：数据库连接已关闭 ---")
@app.route('/admin/report')
def admin_report_page():
    """专门处理管理员报告页面的路由"""
    logging.info("访问管理员报告页面")
    return send_from_directory(app.static_folder, 'index.html')

# --- 服务前端静态文件的路由 ---
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_frontend(path):
    logging.info(f"前端路由请求: /{path}")
    
    # 构建完整的文件系统路径
    full_path = os.path.join(app.static_folder, path)
    
    # 检查请求的是否是实际存在的文件
    if path != "" and os.path.exists(full_path) and os.path.isfile(full_path):
        logging.info(f"提供静态文件: {path}")
        return send_from_directory(app.static_folder, path)
    
    # 检查请求的是否是实际存在的目录
    elif os.path.exists(full_path) and os.path.isdir(full_path):
        index_path = os.path.join(full_path, 'index.html')
        if os.path.exists(index_path):
            logging.info(f"提供目录索引: {path}/index.html")
            return send_from_directory(full_path, 'index.html')
    
    # 所有其他情况返回主 index.html
    logging.info(f"路径不存在，返回主 index.html")
    return send_from_directory(app.static_folder, 'index.html')

# --- 主程序入口 ---
if __name__ == '__main__':
    logging.info("--- 启动 Flask 应用 (同时提供API和前端静态文件) ---")
    # 对于生产部署，请使用 waitress 或 gunicorn 等生产级 WSGI 服务器
    # 例如: waitress-serve --host 0.0.0.0 --port 5000 app:app
    # host='0.0.0.0' 允许从外部IP访问
    app.run(host='0.0.0.0', port=5000, debug=True) # debug=True仅用于开发