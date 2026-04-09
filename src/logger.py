"""
日志模块
负责系统日志记录，只打印核心步骤
"""

import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional, Any

try:
    from .config import config
except ImportError:
    from config import config


class CoreLogger:
    """核心日志记录器"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(CoreLogger, cls).__new__(cls)
            cls._instance._init_logger()
        return cls._instance
    
    def _init_logger(self) -> None:
        """初始化日志记录器"""
        # 获取日志配置
        log_config = config.get_logging_config()
        log_level = getattr(logging, log_config['level'].upper(), logging.INFO)
        log_file = log_config['file']
        
        # 创建日志目录
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 创建logger
        self.logger = logging.getLogger('x_tweet_translator')
        self.logger.setLevel(log_level)
        
        # 清除已有的handler
        self.logger.handlers.clear()
        
        # 控制台handler（只显示INFO及以上级别）
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_format = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_handler.setFormatter(console_format)
        self.logger.addHandler(console_handler)
        
        # 文件handler（记录所有级别）
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=config.get('logging.max_size', 10485760),
            backupCount=config.get('logging.backup_count', 5),
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)
        self.logger.addHandler(file_handler)
        
        # 禁止传播到root logger
        self.logger.propagate = False
    
    def info(self, message: str) -> None:
        """记录核心步骤信息"""
        self.logger.info(message)
    
    def error(self, message: str, exc_info: bool = False) -> None:
        """记录错误信息"""
        self.logger.error(message, exc_info=exc_info)
    
    def warning(self, message: str) -> None:
        """记录警告信息"""
        self.logger.warning(message)
    
    def debug(self, message: str) -> None:
        """记录调试信息（开发时使用）"""
        self.logger.debug(message)
    
    def task_start(self, task_name: str) -> None:
        """记录任务开始"""
        self.info(f"开始执行任务: {task_name}")
    
    def task_end(self, task_name: str, success: bool = True) -> None:
        """记录任务结束"""
        status = "成功" if success else "失败"
        self.info(f"任务结束: {task_name} - {status}")
    
    def api_call(self, api_name: str, action: str) -> None:
        """记录API调用"""
        self.info(f"API调用: {api_name} - {action}")
    
    def tweet_processed(self, tweet_id: str, action: str) -> None:
        """记录推文处理"""
        self.info(f"推文处理: ID={tweet_id} - {action}")
    
    def ui_event(self, event: str, details: str = "") -> None:
        """记录UI事件"""
        if details:
            self.info(f"UI事件: {event} - {details}")
        else:
            self.info(f"UI事件: {event}")
    
    def config_change(self, key: str, old_value: Any, new_value: Any) -> None:
        """记录配置变更"""
        self.info(f"配置变更: {key} = {old_value} -> {new_value}")


# 全局日志实例
logger = CoreLogger()


if __name__ == "__main__":
    # 测试日志功能
    logger.info("这是一条核心步骤日志")
    logger.error("这是一条错误日志")
    logger.warning("这是一条警告日志")
    logger.task_start("测试任务")
    logger.task_end("测试任务", success=True)
    logger.api_call("X API", "获取博主信息")
    logger.tweet_processed("123456", "翻译完成")
    logger.ui_event("按钮点击", "开始任务")
    logger.config_change("blogger.default", "old", "new")