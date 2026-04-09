"""
代理管理模块
负责处理中国网络环境下的代理配置
"""

import requests
from typing import Dict, Optional, Any
from urllib.parse import urlparse

try:
    from .config import config
    from .logger import logger
except ImportError:
    from config import config
    from logger import logger


class ProxyManager:
    """代理管理器"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ProxyManager, cls).__new__(cls)
            cls._instance._init_session()
        return cls._instance
    
    def _init_session(self) -> None:
        """初始化会话"""
        self.session = requests.Session()
        self.proxy_config = config.get_proxy_config()
        
        # 配置代理
        if self.proxy_config:
            self.session.proxies.update(self.proxy_config)
            logger.info(f"代理配置已启用: {self.proxy_config}")
        else:
            logger.info("代理配置未启用")
        
        # 设置超时和重试
        timeout = config.get('proxy.timeout', 30)
        retries = config.get('proxy.retries', 3)
        
        # 配置适配器
        adapter = requests.adapters.HTTPAdapter(
            max_retries=retries,
            pool_connections=10,
            pool_maxsize=10
        )
        self.session.mount('http://', adapter)
        self.session.mount('https://', adapter)
        
        # 设置默认超时（通过适配器设置）
        self.timeout = timeout
    
    def get(self, url: str, **kwargs) -> requests.Response:
        """GET请求（带代理）"""
        logger.api_call("HTTP", f"GET {url}")
        try:
            # 设置默认超时
            kwargs.setdefault('timeout', self.timeout)
            response = self.session.get(url, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            logger.error(f"GET请求失败: {url} - {e}")
            raise
    
    def post(self, url: str, **kwargs) -> requests.Response:
        """POST请求（带代理）"""
        logger.api_call("HTTP", f"POST {url}")
        try:
            # 设置默认超时
            kwargs.setdefault('timeout', self.timeout)
            response = self.session.post(url, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            logger.error(f"POST请求失败: {url} - {e}")
            raise
    
    def test_connection(self, test_url: str = "https://api.twitter.com/2") -> bool:
        """测试代理连接"""
        logger.info("测试代理连接...")
        
        try:
            response = self.session.get(
                test_url,
                timeout=10,
                allow_redirects=False
            )
            
            if response.status_code in [200, 401, 403]:
                # 这些状态码表示连接成功（即使需要认证）
                logger.info("✅ 代理连接测试成功")
                return True
            else:
                logger.warning(f"代理连接测试返回异常状态码: {response.status_code}")
                return False
                
        except requests.exceptions.ConnectTimeout:
            logger.error("❌ 代理连接超时")
            return False
        except requests.exceptions.ProxyError:
            logger.error("❌ 代理错误，请检查代理配置")
            return False
        except requests.exceptions.SSLError:
            logger.error("❌ SSL错误，请检查代理证书")
            return False
        except Exception as e:
            logger.error(f"❌ 代理连接测试失败: {e}")
            return False
    
    def get_proxy_info(self) -> Dict[str, Any]:
        """获取代理信息"""
        if not self.proxy_config:
            return {"enabled": False}
        
        return {
            "enabled": True,
            "http_proxy": self.proxy_config.get('http'),
            "https_proxy": self.proxy_config.get('https'),
            "timeout": config.get('proxy.timeout', 30),
            "retries": config.get('proxy.retries', 3)
        }
    
    def update_proxy_config(self, proxy_config: Optional[Dict[str, str]] = None) -> bool:
        """更新代理配置"""
        try:
            if proxy_config:
                # 更新配置
                config.set('proxy.http', proxy_config.get('http', 'http://127.0.0.1:7890'))
                config.set('proxy.https', proxy_config.get('https', 'http://127.0.0.1:7890'))
                config.set('proxy.enabled', True)
            else:
                # 禁用代理
                config.set('proxy.enabled', False)
            
            # 重新初始化会话
            self._init_session()
            
            logger.info("代理配置已更新")
            return True
            
        except Exception as e:
            logger.error(f"更新代理配置失败: {e}")
            return False


# 全局代理管理器实例
proxy_manager = ProxyManager()


if __name__ == "__main__":
    # 测试代理功能
    print("代理信息:", proxy_manager.get_proxy_info())
    
    # 测试连接
    if proxy_manager.test_connection("https://httpbin.org/ip"):
        print("✅ 代理连接正常")
    else:
        print("❌ 代理连接失败")