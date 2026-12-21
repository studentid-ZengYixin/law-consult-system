"""
Flask应用入口文件
项目启动入口
"""
from app import create_app, db
from sqlalchemy import text

def init_fulltext_index(app):
    """启动时检查并创建 FULLTEXT 全文索引"""
    with app.app_context():
        # 创建 legal_case 表 FULLTEXT 索引
        try:
            result = db.session.execute(text("SHOW INDEX FROM legal_case WHERE Index_type = 'FULLTEXT'"))
            existing_indexes = [row[2] for row in result.fetchall()]
            
            if not existing_indexes:
                print('正在创建 legal_case 表 FULLTEXT 全文索引...')
                db.session.execute(text("""
                    CREATE FULLTEXT INDEX idx_legal_case_fulltext 
                    ON legal_case (facts, judgment) 
                    WITH PARSER ngram
                """))
                db.session.commit()
                print('  - legal_case 表 FULLTEXT 全文索引创建成功')
            else:
                print(f'  - legal_case 表 FULLTEXT 全文索引已存在: {existing_indexes}')
        except Exception as e:
            db.session.rollback()
            print(f'  - legal_case 表 FULLTEXT 索引初始化跳过: {str(e)[:80]}')
        
        # 创建 legal_knowledge 表 FULLTEXT 索引
        try:
            result = db.session.execute(text("SHOW INDEX FROM legal_knowledge WHERE Index_type = 'FULLTEXT'"))
            existing_indexes = [row[2] for row in result.fetchall()]
            
            if not existing_indexes:
                print('正在创建 legal_knowledge 表 FULLTEXT 全文索引...')
                db.session.execute(text("""
                    CREATE FULLTEXT INDEX idx_legal_knowledge_fulltext 
                    ON legal_knowledge (title, content) 
                    WITH PARSER ngram
                """))
                db.session.commit()
                print('  - legal_knowledge 表 FULLTEXT 全文索引创建成功')
            else:
                print(f'  - legal_knowledge 表 FULLTEXT 全文索引已存在: {existing_indexes}')
        except Exception as e:
            db.session.rollback()
            print(f'  - legal_knowledge 表 FULLTEXT 索引初始化跳过: {str(e)[:80]}')

if __name__ == '__main__':
    app = create_app('development')
    
    print('=' * 50)
    print('法律咨询平台后端服务启动中...')
    print('服务访问地址：http://0.0.0.0:5000')
    print('=' * 50)
    
    # 启动前检查并创建 FULLTEXT 索引
    init_fulltext_index(app)
    
    app.run(host='0.0.0.0', port=5000, debug=True)
