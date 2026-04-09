"""
任务调度模块
负责1分钟定时任务的调度和管理
"""

import time
import threading
from datetime import datetime
from typing import Dict, Optional, Any, Callable

try:
    from .config import config
    from .logger import logger
    from .x_client import x_client
    from .translator import translator
    from .storage import db
except ImportError:
    from config import config
    from logger import logger
    from x_client import x_client
    from translator import translator
    from storage import db


class TaskScheduler:
    """任务调度器"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TaskScheduler, cls).__new__(cls)
            cls._instance._init_scheduler()
        return cls._instance
    
    def _init_scheduler(self):
        """初始化调度器"""
        self.running = False
        self.thread = None
        self.interval = config.get_scheduler_interval()  # 默认60秒
        self.current_blogger = config.get_current_blogger()
        self.last_execution = None
        self.execution_count = 0
        self.error_count = 0
        
        # 任务锁，防止并发执行
        self.task_lock = threading.Lock()
        
        logger.info(f"任务调度器初始化完成")
        logger.info(f"默认博主: {self.current_blogger}")
        logger.info(f"默认间隔: {self.interval}秒")
    
    def start(self):
        """启动调度器"""
        if self.running:
            logger.warning("调度器已经在运行")
            return False
        
        logger.task_start("任务调度器")
        self.running = True
        
        # 创建并启动线程
        self.thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.thread.start()
        
        logger.info(f"✅ 任务调度器已启动")
        logger.info(f"   监控博主: {self.current_blogger}")
        logger.info(f"   执行间隔: {self.interval}秒")
        
        return True
    
    def stop(self):
        """停止调度器"""
        if not self.running:
            logger.warning("调度器未在运行")
            return False
        
        logger.info("正在停止任务调度器...")
        self.running = False
        
        # 等待线程结束
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5)
        
        logger.task_end("任务调度器", success=True)
        logger.info("✅ 任务调度器已停止")
        
        return True
    
    def _run_scheduler(self):
        """调度器主循环"""
        logger.info("调度器线程启动")
        
        try:
            while self.running:
                # 计算下一次执行时间
                next_run = time.time() + self.interval
                
                # 执行任务
                self._execute_task()
                
                # 等待直到下一次执行时间
                while self.running and time.time() < next_run:
                    time.sleep(1)  # 每秒检查一次
                    
        except Exception as e:
            logger.error(f"调度器线程异常: {e}")
            self.running = False
    
    def _execute_task(self):
        """执行定时任务"""
        # 检查任务锁，防止并发
        if not self.task_lock.acquire(blocking=False):
            logger.warning("上一个任务仍在执行，跳过本次执行")
            return
        
        try:
            self.execution_count += 1
            self.last_execution = datetime.now()
            
            logger.info(f"开始执行第{self.execution_count}次定时任务")
            logger.info(f"监控博主: {self.current_blogger}")
            
            # 执行核心任务
            result = self._fetch_and_process_tweet()
            
            if result['success']:
                logger.info(f"✅ 第{self.execution_count}次任务执行成功 - {result['reason']}")
                self.error_count = 0  # 重置错误计数
            else:
                # 根据失败原因记录不同的日志级别
                reason = result['reason']
                tweet_id = result.get('tweet_id')
                
                if reason == '未获取到新推文':
                    # 未获取到新推文是正常情况，不增加错误计数
                    logger.info(f"📭 第{self.execution_count}次任务: {reason}")
                elif reason == '推文已存在':
                    # 推文已存在也是正常情况
                    logger.info(f"📝 第{self.execution_count}次任务: {reason} (ID: {tweet_id})")
                else:
                    # 真正的执行失败
                    logger.warning(f"⚠️ 第{self.execution_count}次任务执行失败: {reason}")
                    self.error_count += 1
                    
                    # 如果连续失败次数过多，可以考虑暂停调度器
                    if self.error_count >= 5:
                        logger.error(f"连续失败{self.error_count}次，建议检查系统状态")
            
            # 更新统计信息
            self._update_stats()
            
        except Exception as e:
            logger.error(f"任务执行异常: {e}")
            self.error_count += 1
        finally:
            self.task_lock.release()
    
    def _fetch_and_process_tweet(self) -> Dict[str, Any]:
        """
        获取并处理推文（核心业务逻辑）
        返回字典包含：
        - success: bool - 是否成功执行
        - reason: str - 执行结果原因
        - tweet_id: str - 处理的推文ID（如果有）
        """
        try:
            # 1. 获取博主最新信息
            logger.info(f"获取博主 {self.current_blogger} 信息...")
            blogger_info = x_client.get_user_info(self.current_blogger)
            
            if not blogger_info:
                logger.error(f"无法获取博主 {self.current_blogger} 的信息")
                return {
                    'success': False,
                    'reason': '无法获取博主信息',
                    'tweet_id': None
                }
            
            # 保存博主信息到数据库
            db.save_blogger(blogger_info)
            logger.info(f"博主信息已更新: {blogger_info['followers_count']:,} 粉丝")
            
            # 2. 获取最新一条推文
            logger.info(f"获取 {self.current_blogger} 的最新推文...")
            latest_tweet = x_client.get_latest_tweet(self.current_blogger)
            
            if not latest_tweet:
                logger.info(f"未获取到 {self.current_blogger} 的新推文")
                return {
                    'success': False,
                    'reason': '未获取到新推文',
                    'tweet_id': None
                }
            
            tweet_id = latest_tweet['tweet_id']
            
            # 检查是否重复
            if db.is_duplicate_tweet(tweet_id):
                logger.info(f"推文 {tweet_id} 已存在，跳过处理")
                return {
                    'success': False,
                    'reason': '推文已存在',
                    'tweet_id': tweet_id
                }
            
            # 准备推文数据
            new_tweet = {
                'tweet_id': tweet_id,
                'text': latest_tweet['text'],
                'created_at': latest_tweet['created_at'],
                'user_id': blogger_info['id'],
                'username': self.current_blogger,
                'metrics': latest_tweet['metrics'],
                'lang': latest_tweet.get('lang', 'en'),
                'is_retweet': latest_tweet['text'].startswith('RT @')  # 标记是否为转发
            }
            
            tweet_id = new_tweet['tweet_id']
            logger.info(f"获取到新推文: {tweet_id}")
            logger.info(f"推文内容: {new_tweet['text'][:100]}...")
            
            # 4. 翻译推文
            logger.info(f"翻译推文 {tweet_id}...")
            translated_text = translator.translate(new_tweet['text'])
            logger.info(f"翻译完成: {translated_text[:100]}...")
            
            # 5. 保存到数据库
            logger.info(f"保存推文 {tweet_id} 到数据库...")
            tweet_data = {
                'tweet_id': tweet_id,
                'blogger_username': self.current_blogger,
                'original_text': new_tweet['text'],
                'translated_text': translated_text,
                'created_at': new_tweet['created_at'],
                'translated_at': datetime.now().isoformat(),
                'status': 'pending'  # 默认待发布
            }
            
            saved_id = db.save_tweet(tweet_data)
            logger.info(f"推文保存成功: ID={saved_id}")
            
            # 6. 根据配置决定是否自动发布
            auto_publish = config.get('handlers.publish.auto_publish', False)
            
            if auto_publish:
                logger.info(f"自动发布推文 {tweet_id}...")
                # x_client已经在文件开头导入
                publish_result = x_client.post_tweet(translated_text)
                
                if publish_result and publish_result.get('success'):
                    # 更新数据库状态为已发布
                    db.update_tweet_status(tweet_id, 'published')
                    logger.info(f"✅ 推文自动发布成功: {publish_result.get('id', '未知ID')}")
                    logger.info(f"   推文URL: {publish_result.get('url', '')}")
                else:
                    logger.error(f"❌ 推文自动发布失败")
                    # 保持待发布状态，稍后可以重试
            else:
                logger.info(f"推文 {tweet_id} 已保存为待发布（手动发布模式）")
                
            # 7. 记录处理日志
            logger.tweet_processed(tweet_id, "定时任务处理完成")
            
            return {
                'success': True,
                'reason': '成功处理新推文',
                'tweet_id': tweet_id
            }
            
        except Exception as e:
            logger.error(f"处理推文失败: {e}")
            return {
                'success': False,
                'reason': f'处理异常: {str(e)}',
                'tweet_id': None
            }
    
    def _update_stats(self):
        """更新统计信息"""
        stats = db.get_stats()
        logger.info(f"当前统计: 总推文={stats['total']}, 待发布={stats['pending']}, 已发布={stats['published']}")
    
    def update_blogger(self, new_blogger: str) -> bool:
        """更新监控的博主"""
        try:
            old_blogger = self.current_blogger
            self.current_blogger = new_blogger
            
            # 更新配置
            config.set('blogger.default', new_blogger)
            
            logger.config_change('blogger.default', old_blogger, new_blogger)
            logger.info(f"监控博主已更新: {old_blogger} -> {new_blogger}")
            
            return True
            
        except Exception as e:
            logger.error(f"更新博主失败: {e}")
            return False
    
    def update_interval(self, new_interval: int) -> bool:
        """更新任务间隔"""
        try:
            if new_interval < 10:  # 最小10秒，避免过于频繁
                new_interval = 10
                logger.warning(f"间隔时间过短，已调整为最小10秒")
            
            old_interval = self.interval
            self.interval = new_interval
            
            # 更新配置
            config.set('scheduler.default_interval', new_interval)
            
            logger.config_change('scheduler.default_interval', old_interval, new_interval)
            logger.info(f"任务间隔已更新: {old_interval}秒 -> {new_interval}秒")
            
            return True
            
        except Exception as e:
            logger.error(f"更新间隔失败: {e}")
            return False
    
    def get_status(self) -> Dict[str, Any]:
        """获取调度器状态"""
        return {
            'running': self.running,
            'current_blogger': self.current_blogger,
            'interval': self.interval,
            'last_execution': self.last_execution.isoformat() if self.last_execution else None,
            'execution_count': self.execution_count,
            'error_count': self.error_count,
            'next_execution_in': self._get_next_execution_time()
        }
    
    def _get_next_execution_time(self) -> Optional[float]:
        """获取下次执行时间（秒）"""
        if not self.running or not self.last_execution:
            return None
        
        next_time = self.last_execution.timestamp() + self.interval
        return max(0, next_time - time.time())
    
    def execute_now(self) -> bool:
        """立即执行一次任务"""
        if not self.running:
            logger.warning("调度器未运行，无法立即执行")
            return False
        
        logger.info("手动触发立即执行")
        
        # 在新线程中执行，避免阻塞
        thread = threading.Thread(target=self._execute_task, daemon=True)
        thread.start()
        
        return True
    
    def init(self):
        """初始化调度器（供主程序调用）"""
        # 已经初始化过了
        pass


# 全局调度器实例
scheduler = TaskScheduler()


if __name__ == "__main__":
    # 测试调度器
    print("测试任务调度器...")
    
    # 获取状态
    status = scheduler.get_status()
    print(f"初始状态: 运行={status['running']}, 博主={status['current_blogger']}, 间隔={status['interval']}秒")
    
    # 测试更新配置
    print("\n测试更新配置...")
    scheduler.update_blogger("Twitter")
    scheduler.update_interval(30)
    
    # 获取更新后的状态
    status = scheduler.get_status()
    print(f"更新后状态: 博主={status['current_blogger']}, 间隔={status['interval']}秒")
    
    # 恢复默认配置
    scheduler.update_blogger("WatcherGuru")
    scheduler.update_interval(60)
    
    # 测试立即执行（不启动调度器）
    print("\n测试立即执行（单次）...")
    
    # 手动执行一次任务
    import time as ttime
    start_time = ttime.time()
    
    # 创建新线程执行任务
    import threading
    def test_single_execution():
        success = scheduler._fetch_and_process_tweet()
        print(f"单次执行结果: {'成功' if success else '失败或未获取到新推文'}")
    
    thread = threading.Thread(target=test_single_execution, daemon=True)
    thread.start()
    thread.join(timeout=30)
    
    elapsed = ttime.time() - start_time
    print(f"执行耗时: {elapsed:.2f}秒")
    
    # 显示统计
    stats = db.get_stats()
    print(f"\n数据库统计: 总推文={stats['total']}, 待发布={stats['pending']}, 已发布={stats['published']}")
    
    print("\n测试完成！")
    print("注意：完整调度器测试需要调用 start() 和 stop() 方法")