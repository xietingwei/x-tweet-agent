"""
配置管理模块
负责加载和管理系统配置，支持动态更新
"""

import os
import yaml
from typing import Any, Dict, Optional
from pathlib import Path


class Config:
    """配置管理器"""
    
    _instance = None
    _config: Dict[str, Any] = {}
    _config_file: str = ""
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._config:
            self._load_config()
    
    def _load_config(self) -> None:
        """加载配置文件"""
        # 确定配置文件路径
        config_paths = [
            "config.yaml",
            "../config.yaml",
            "config/config.yaml",
        ]
        
        for path in config_paths:
            if Path(path).exists():
                self._config_file = path
                break
        else:
            raise FileNotFoundError("未找到配置文件 config.yaml")
        
        # 加载YAML配置
        with open(self._config_file, 'r', encoding='utf-8') as f:
            self._config = yaml.safe_load(f)
        
        # 设置默认值
        self._set_defaults()
        
        print(f"✅ 配置文件加载成功: {self._config_file}")
    
    def _set_defaults(self) -> None:
        """设置配置默认值"""
        defaults = {
            'app': {
                'name': 'X推文翻译系统',
                'version': '1.0.0',
                'debug': False
            },
            'blogger': {
                'default': 'WatcherGuru',
                'auto_refresh': True
            },
            'scheduler': {
                'default_interval': 60,
                'enabled': False,
                'max_retries': 3
            },
            'proxy': {
                'enabled': True,
                'http': 'http://127.0.0.1:7890',
                'https': 'http://127.0.0.1:7890',
                'timeout': 30,
                'retries': 3
            },
            'ui': {
                'host': '0.0.0.0',
                'port': 8080,
                'refresh_interval': 2000,
                'max_display': 20
            },
            'logging': {
                'level': 'INFO',
                'file': 'logs/app.log',
                'max_size': 10485760,
                'backup_count': 5
            }
        }
        
        # 合并默认值
        for section, values in defaults.items():
            if section not in self._config:
                self._config[section] = values
            else:
                for key, value in values.items():
                    if key not in self._config[section]:
                        self._config[section][key] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值，支持点分隔符"""
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key: str, value: Any) -> bool:
        """设置配置值（临时，不保存到文件）"""
        keys = key.split('.')
        config = self._config
        
        # 遍历到倒数第二个键
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        # 设置最后一个键的值
        config[keys[-1]] = value
        return True
    
    def update_and_save(self, updates: Dict[str, Any]) -> bool:
        """更新配置并保存到文件"""
        try:
            # 更新内存中的配置
            for key, value in updates.items():
                self.set(key, value)
            
            # 保存到文件
            with open(self._config_file, 'w', encoding='utf-8') as f:
                yaml.dump(self._config, f, default_flow_style=False, allow_unicode=True)
            
            print(f"✅ 配置文件已更新: {self._config_file}")
            return True
            
        except Exception as e:
            print(f"❌ 保存配置失败: {e}")
            return False
    
    def get_proxy_config(self) -> Optional[Dict[str, str]]:
        """获取代理配置"""
        if not self.get('proxy.enabled', True):
            return None
        
        return {
            'http': self.get('proxy.http'),
            'https': self.get('proxy.https')
        }
    
    def get_current_blogger(self) -> str:
        """获取当前监控的博主"""
        return self.get('blogger.default', 'WatcherGuru')
    
    def get_scheduler_interval(self) -> int:
        """获取任务调度间隔（秒）"""
        return self.get('scheduler.default_interval', 60)
    
    def is_scheduler_enabled(self) -> bool:
        """检查调度器是否启用"""
        return self.get('scheduler.enabled', False)
    
    def get_ui_config(self) -> Dict[str, Any]:
        """获取UI配置"""
        return {
            'host': self.get('ui.host', '0.0.0.0'),
            'port': self.get('ui.port', 8080)
        }
    
    def get_logging_config(self) -> Dict[str, Any]:
        """获取日志配置"""
        return {
            'level': self.get('logging.level', 'INFO'),
            'file': self.get('logging.file', 'logs/app.log')
        }
    
    def to_dict(self) -> Dict[str, Any]:
        """返回完整的配置字典"""
        return self._config.copy()


# 全局配置实例
config = Config()


if __name__ == "__main__":
    # 测试配置加载
    print("当前配置:")
    print(f"默认博主: {config.get_current_blogger()}")
    print(f"任务周期: {config.get_scheduler_interval()}秒")
    print(f"代理配置: {config.get_proxy_config()}")
    print(f"UI地址: {config.get_ui_config()}")