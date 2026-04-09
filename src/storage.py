"""
数据存储模块
负责推文数据的本地存储和管理
"""

import sqlite3
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple

try:
    from .config import config
    from .logger import logger
except ImportError:
    from config import config
    from logger import logger


class Database:
    """数据库管理类"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Database, cls).__new__(cls)
            cls._instance._init_database()
        return cls._instance
    
    def _init_database(self):
        """初始化数据库"""
        self.db_path = Path(config.get('storage.database', 'data/tweets.db'))
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.conn = None
        self._connect()
        self._create_tables()
        
        logger.info(f"数据库初始化完成: {self.db_path}")
    
    def _connect(self):
        """连接数据库（线程安全）"""
        if self.conn is None:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.conn.row_factory = sqlite3.Row
    
    def _create_tables(self):
        """创建数据表"""
        cursor = self.conn.cursor()
        
        # 博主表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS bloggers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            name TEXT,
            followers_count INTEGER DEFAULT 0,
            tweet_count INTEGER DEFAULT 0,
            profile_image_url TEXT,
            description TEXT,
            last_updated TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # 推文表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS tweets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tweet_id TEXT UNIQUE NOT NULL,          -- X平台推文ID
            blogger_username TEXT NOT NULL,         -- 博主用户名
            original_text TEXT NOT NULL,            -- 原始推文
            translated_text TEXT,                   -- 翻译后文本
            created_at TIMESTAMP,                   -- 推文发布时间
            translated_at TIMESTAMP,                -- 翻译时间
            status TEXT DEFAULT 'pending',          -- 状态: pending/published/deleted
            content_hash TEXT UNIQUE,               -- 内容哈希（防重复）
            metadata TEXT DEFAULT '{}',             -- 扩展元数据（JSON格式）
            published_at TIMESTAMP,                 -- 发布时间
            deleted_at TIMESTAMP,                   -- 删除时间
            archived BOOLEAN DEFAULT FALSE,         -- 是否归档
            created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            FOREIGN KEY (blogger_username) REFERENCES bloggers(username)
        )
        ''')
        
        # 处理日志表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS processing_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tweet_id INTEGER,
            handler_name TEXT,                      -- 处理器名称
            action TEXT,                            -- 执行动作
            result TEXT DEFAULT '{}',               -- 处理结果（JSON）
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            FOREIGN KEY (tweet_id) REFERENCES tweets(id)
        )
        ''')
        
        # 创建索引
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_tweets_status ON tweets(status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_tweets_blogger ON tweets(blogger_username)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_tweets_created ON tweets(created_at DESC)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_tweets_hash ON tweets(content_hash)')
        
        self.conn.commit()
        cursor.close()
    
    def save_blogger(self, blogger_data: Dict[str, Any]) -> int:
        """保存博主信息"""
        cursor = self.conn.cursor()
        
        try:
            cursor.execute('''
            INSERT OR REPLACE INTO bloggers 
            (username, name, followers_count, tweet_count, profile_image_url, description, last_updated)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                blogger_data['username'],
                blogger_data.get('name'),
                blogger_data.get('followers_count', 0),
                blogger_data.get('tweet_count', 0),
                blogger_data.get('profile_image_url'),
                blogger_data.get('description'),
                datetime.now().isoformat()
            ))
            
            blogger_id = cursor.lastrowid
            self.conn.commit()
            
            logger.tweet_processed(blogger_data['username'], "博主信息保存")
            return blogger_id
            
        except Exception as e:
            self.conn.rollback()
            logger.error(f"保存博主信息失败: {e}")
            raise
        finally:
            cursor.close()
    
    def save_tweet(self, tweet_data: Dict[str, Any]) -> int:
        """保存推文"""
        cursor = self.conn.cursor()
        
        try:
            # 计算内容哈希（防重复）
            content_to_hash = tweet_data['original_text']
            content_hash = hashlib.md5(content_to_hash.encode()).hexdigest()
            
            cursor.execute('''
            INSERT INTO tweets 
            (tweet_id, blogger_username, original_text, translated_text, created_at, 
             translated_at, status, content_hash, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(tweet_id) DO UPDATE SET
                translated_text = excluded.translated_text,
                translated_at = excluded.translated_at,
                status = excluded.status,
                metadata = excluded.metadata
            ''', (
                tweet_data['tweet_id'],
                tweet_data['blogger_username'],
                tweet_data['original_text'],
                tweet_data.get('translated_text'),
                tweet_data.get('created_at'),
                tweet_data.get('translated_at'),
                tweet_data.get('status', 'pending'),
                content_hash,
                json.dumps(tweet_data.get('metadata', {}))
            ))
            
            tweet_id = cursor.lastrowid
            self.conn.commit()
            
            logger.tweet_processed(tweet_data['tweet_id'], "推文保存")
            return tweet_id
            
        except Exception as e:
            self.conn.rollback()
            logger.error(f"保存推文失败: {e}")
            raise
        finally:
            cursor.close()
    
    def is_duplicate_tweet(self, tweet_id: str) -> bool:
        """检查推文ID是否重复"""
        cursor = self.conn.cursor()
        try:
            cursor.execute('SELECT 1 FROM tweets WHERE tweet_id = ?', (tweet_id,))
            return cursor.fetchone() is not None
        finally:
            cursor.close()
    
    def is_duplicate_content(self, content_hash: str) -> bool:
        """检查内容哈希是否重复"""
        cursor = self.conn.cursor()
        try:
            cursor.execute('SELECT 1 FROM tweets WHERE content_hash = ?', (content_hash,))
            return cursor.fetchone() is not None
        finally:
            cursor.close()
    
    def update_tweet_status(self, tweet_id: str, status: str, **kwargs) -> bool:
        """更新推文状态"""
        cursor = self.conn.cursor()
        
        try:
            update_fields = ['status = ?']
            params = [status]
            
            # 根据状态设置时间戳
            if status == 'published':
                update_fields.append('published_at = ?')
                params.append(datetime.now().isoformat())
            elif status == 'deleted':
                update_fields.append('deleted_at = ?')
                params.append(datetime.now().isoformat())
            
            # 添加其他更新字段
            for key, value in kwargs.items():
                if key in ['translated_text', 'metadata']:
                    update_fields.append(f'{key} = ?')
                    if key == 'metadata' and isinstance(value, dict):
                        params.append(json.dumps(value))
                    else:
                        params.append(value)
            
            params.append(tweet_id)
            
            query = f'''
            UPDATE tweets 
            SET {', '.join(update_fields)}
            WHERE tweet_id = ?
            '''
            
            cursor.execute(query, params)
            self.conn.commit()
            
            affected = cursor.rowcount > 0
            if affected:
                logger.tweet_processed(tweet_id, f"状态更新为: {status}")
            
            return affected
            
        except Exception as e:
            self.conn.rollback()
            logger.error(f"更新推文状态失败: {e}")
            return False
        finally:
            cursor.close()
    
    def get_tweet(self, tweet_id: str) -> Optional[Dict[str, Any]]:
        """获取单个推文"""
        cursor = self.conn.cursor()
        try:
            cursor.execute('''
            SELECT * FROM tweets WHERE tweet_id = ?
            ''', (tweet_id,))
            
            row = cursor.fetchone()
            if row:
                return self._row_to_dict(row)
            return None
        finally:
            cursor.close()
    
    def get_tweets(self, limit: int = 20, status: Optional[str] = None, 
                   blogger: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取推文列表"""
        cursor = self.conn.cursor()
        try:
            query = 'SELECT * FROM tweets WHERE 1=1'
            params = []
            
            if status:
                query += ' AND status = ?'
                params.append(status)
            
            if blogger:
                query += ' AND blogger_username = ?'
                params.append(blogger)
            
            query += ' ORDER BY created_at DESC LIMIT ?'
            params.append(limit)
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            return [self._row_to_dict(row) for row in rows]
        finally:
            cursor.close()
    
    def get_blogger(self, username: str) -> Optional[Dict[str, Any]]:
        """获取博主信息"""
        cursor = self.conn.cursor()
        try:
            cursor.execute('''
            SELECT * FROM bloggers WHERE username = ?
            ''', (username,))
            
            row = cursor.fetchone()
            if row:
                return self._row_to_dict(row)
            return None
        finally:
            cursor.close()
    
    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        cursor = self.conn.cursor()
        try:
            stats = {}
            
            # 总推文数
            cursor.execute('SELECT COUNT(*) as total FROM tweets')
            stats['total'] = cursor.fetchone()[0]
            
            # 按状态统计
            cursor.execute('''
            SELECT status, COUNT(*) as count 
            FROM tweets 
            GROUP BY status
            ''')
            
            for row in cursor.fetchall():
                stats[row['status']] = row['count']
            
            # 确保所有状态都有值
            for status in ['pending', 'published', 'deleted']:
                if status not in stats:
                    stats[status] = 0
            
            # 博主数量
            cursor.execute('SELECT COUNT(*) as blogger_count FROM bloggers')
            stats['blogger_count'] = cursor.fetchone()[0]
            
            return stats
            
        finally:
            cursor.close()
    
    def _row_to_dict(self, row) -> Dict[str, Any]:
        """将数据库行转换为字典"""
        result = {}
        for key in row.keys():
            value = row[key]
            
            # 处理JSON字段
            if key == 'metadata' and value:
                try:
                    value = json.loads(value)
                except:
                    value = {}
            
            result[key] = value
        
        return result
    
    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
            self.conn = None
            logger.info("数据库连接已关闭")


# 全局数据库实例
db = Database()


def init_database():
    """初始化数据库（供外部调用）"""
    # 数据库已经在Database类初始化时创建
    pass


def backup_database():
    """备份数据库"""
    try:
        backup_dir = Path(config.get('storage.backup_dir', 'data/backups'))
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = backup_dir / f'tweets_{timestamp}.db'
        
        # 简单的备份：复制数据库文件
        import shutil
        shutil.copy2(db.db_path, backup_path)
        
        logger.info(f"数据库已备份: {backup_path}")
        return str(backup_path)
        
    except Exception as e:
        logger.error(f"数据库备份失败: {e}")
        return None


if __name__ == "__main__":
    # 测试数据库功能
    print("测试数据库功能...")
    
    # 测试博主保存
    blogger_data = {
        'username': 'WatcherGuru',
        'name': 'Watcher Guru',
        'followers_count': 2500000,
        'tweet_count': 15200,
        'description': 'Crypto & stock market insights'
    }
    
    blogger_id = db.save_blogger(blogger_data)
    print(f"✅ 博主保存成功: ID={blogger_id}")
    
    # 测试推文保存
    tweet_data = {
        'tweet_id': 'test_123456',
        'blogger_username': 'WatcherGuru',
        'original_text': 'Bitcoin is breaking out!',
        'translated_text': '比特币正在突破！',
        'created_at': datetime.now().isoformat(),
        'translated_at': datetime.now().isoformat(),
        'status': 'pending'
    }
    
    tweet_id = db.save_tweet(tweet_data)
    print(f"✅ 推文保存成功: ID={tweet_id}")
    
    # 测试重复检查
    is_dup = db.is_duplicate_tweet('test_123456')
    print(f"✅ 重复检查: {is_dup}")
    
    # 测试状态更新
    updated = db.update_tweet_status('test_123456', 'published')
    print(f"✅ 状态更新: {updated}")
    
    # 测试获取推文
    tweet = db.get_tweet('test_123456')
    print(f"✅ 获取推文: {tweet['original_text']}")
    
    # 测试统计
    stats = db.get_stats()
    print(f"✅ 统计信息: {stats}")
    
    print("\n🎉 数据库测试完成！")
    
    # 清理测试数据
    cursor = db.conn.cursor()
    cursor.execute("DELETE FROM tweets WHERE tweet_id LIKE 'test_%'")
    db.conn.commit()
    cursor.close()