import pymysql

def get_db_connection():
    return pymysql.connect(
        host='192.168.0.250',
        user='usertk',
        password='pwtk',
        db='tikkle_db',
        port=3306,
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )