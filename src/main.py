"""
主程序入口
启动X推文翻译系统的所有组件
"""

import sys
import os
import signal
import time
from typing import Dict, Any

# 添加src目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import config
from logger import logger
from scheduler import scheduler
from web_server import web_server, start_web_server, stop_web_server


class XTweetTranslator:
    """X推文翻译系统主程序"""
    
    def __init__(self):
        self.web_ui = None
        self.running = False
        
        # 注册信号处理器
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        logger.info("X推文翻译系统初始化完成")
    
    def start(self):
        """启动系统"""
        try:
            logger.info("=" * 60)
            logger.info("🚀 启动X推文翻译系统")
            logger.info("=" * 60)
            
            # 显示系统信息
            self._show_system_info()
            
            # 初始化调度器
            scheduler.init()
            
            # 启动Web服务器
            start_web_server()
            
            # 根据配置决定是否自动启动调度器
            if config.get("scheduler.enabled", False):
                logger.info("自动启动任务调度器...")
                scheduler.start()
            
            self.running = True
            
            logger.info("✅ 系统启动完成")
            logger.info(f"   访问地址: http://{config.get_ui_config()['host']}:{config.get_ui_config()['port']}")
            logger.info("   按Ctrl+C停止系统")
            
            # 保持主线程运行
            self._keep_alive()
            
        except KeyboardInterrupt:
            self.stop()
        except Exception as e:
            logger.error(f"系统启动失败: {e}")
            self.stop()
    
    def stop(self):
        """停止系统"""
        if not self.running:
            return
        
        logger.info("正在停止系统...")
        
        # 停止调度器
        scheduler.stop()
        
        # 停止Web服务器
        stop_web_server()
        
        self.running = False
        
        logger.info("✅ 系统已停止")
    
    def _show_system_info(self):
        """显示系统信息"""
        logger.info("📋 系统配置:")
        logger.info(f"   应用名称: {config.get('app.name')}")
        logger.info(f"   版本: {config.get('app.version')}")
        logger.info(f"   默认博主: {config.get_current_blogger()}")
        logger.info(f"   任务间隔: {config.get('scheduler.default_interval')}秒")
        logger.info(f"   代理启用: {config.get('proxy.enabled')}")
        logger.info(f"   Web UI: http://{config.get_ui_config()['host']}:{config.get_ui_config()['port']}")
        logger.info("")
    
    def _keep_alive(self):
        """保持主线程运行"""
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()
    
    def _signal_handler(self, signum, frame):
        """信号处理器"""
        logger.info(f"收到信号 {signum}，正在停止系统...")
        self.stop()
        sys.exit(0)


def main():
    """主函数"""
    app = XTweetTranslator()
    app.start()


if __name__ == "__main__":
    main()