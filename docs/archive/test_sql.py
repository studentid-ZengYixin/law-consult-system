import pymysql
conn = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='123456', database='law_platform', charset='utf8mb4')
cur = conn.cursor()
sql = "SELECT MATCH(facts, judgment) AGAINST('合同' IN BOOLEAN MODE) as score, id, title FROM legal_case WHERE MATCH(facts, judgment) AGAINST('合同' IN BOOLEAN MODE) LIMIT 5"
cur.execute(sql)
print(cur.fetchall())
conn.close()
