from flask import Blueprint, request, jsonify
from app.include.conn import get_db_connection
import traceback

notice_list_bp = Blueprint('notice_list_bp', __name__)

@notice_list_bp.route('/notice_list', methods=['POST'])
def notice_list():
    try:
        data = request.get_json(silent=True) or {}
        page = max(int(data.get('page', 1)), 1)
        limit = 10
        offset = (page - 1) * limit

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) AS total FROM board")
        total = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT idx, title, w_name, reg_date
            FROM board
            ORDER BY idx DESC
            LIMIT %s OFFSET %s
        """, (limit, offset))
        rows = cursor.fetchall()

        result = []
        for row in rows:
            reg_date = row["reg_date"]
            # 이미 문자열이면 그대로, datetime이면 포맷 변환
            if hasattr(reg_date, "strftime"):
                reg_date = reg_date.strftime("%Y-%m-%d %H:%M:%S")

            result.append({
                "idx": row["idx"],
                "title": row["title"],
                "w_name": row["w_name"],
                "reg_date": reg_date
            })

        return jsonify(result="ok", data=result, total=total)

    except Exception as e:
        traceback.print_exc()
        return jsonify(result="error", message=str(e)), 500

    finally:
        try:
            cursor.close()
            conn.close()
        except:
            pass
