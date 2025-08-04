from flask import Blueprint, request, jsonify
from app.include.conn import get_db_connection

contents_list_bp = Blueprint('contents_list_bp', __name__)

@contents_list_bp.route('/contents_list', methods=['POST'])
def contents_list():
    conn = None
    try:
        conn = get_db_connection()
        data = request.get_json()

        page = int(data.get('page', 1))
        category = data.get('category', 'all')
        limit = 10
        offset = (page - 1) * limit

        cursor = conn.cursor()

        count_base_query = "SELECT COUNT(*) AS total FROM events"
        select_base_query = "SELECT event_id, title, category, start_date, end_date FROM events"
        
        where_clause = ""
        params = []

        if category and category.lower() != 'all':
            where_clause = " WHERE category = %s"
            params.append(category)

        final_count_query = count_base_query + where_clause
        cursor.execute(final_count_query, tuple(params))
        total_row = cursor.fetchone()
        total = total_row['total'] if total_row else 0
        
        final_select_query = f"{select_base_query}{where_clause} ORDER BY event_id DESC LIMIT %s OFFSET %s"
        
        select_params = params + [limit, offset]
        
        cursor.execute(final_select_query, tuple(select_params))
        rows = cursor.fetchall()
        
        cursor.close()

        result = [{
            "event_id": row["event_id"],
            "title": row["title"],
            "category": row["category"],
            "start_date": str(row["start_date"]) if row["start_date"] else None, # 날짜/시간 객체는 문자열로 변환
            "end_date": str(row["end_date"]) if row["end_date"] else None,
        } for row in rows]

        return jsonify(result="ok", data=result, total=total)

    except Exception as e:
        print(f"Error occurred: {e}")
        return jsonify(result="error", message="서버 오류가 발생했습니다."), 500
    finally:
        if conn:
            conn.close()