import pymysql
import json

conn = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='123456', database='law_platform', charset='utf8mb4')
cur = conn.cursor()

keyword = '合同'
case_type = ''
page = 1
page_size = 10
offset = (page - 1) * page_size

# Test FULLTEXT search
sql = """
    SELECT id, case_number, title, case_type, court, judgment_date,
           facts, judgment, legal_basis, create_time,
           MATCH(facts, judgment) AGAINST(%s IN BOOLEAN MODE) as similarity_score
    FROM legal_case
    WHERE MATCH(facts, judgment) AGAINST(%s IN BOOLEAN MODE)
"""
params = (keyword, keyword)

if case_type:
    sql += " AND case_type = %s"
    params = (keyword, keyword, case_type)

sql += " ORDER BY similarity_score DESC LIMIT %s OFFSET %s"
params += (page_size, offset)

print("SQL:", sql)
print("Params:", params)

cur.execute(sql, params)
rows = cur.fetchall()
print("Rows:", len(rows))
for row in rows[:2]:
    print(row)

conn.close()
