"""
推文发布模块 v2 - 使用X API v2进行发布
解决Tweepy 404 Not Found问题
"""

import requests
import json
from typing import Dict, Optional, Any
from datetime import datetime
import hmac
import hashlib
import base64
import urllib.parse

try:
    from .config import config
    from .logger import logger
    from .proxy_manager import proxy_manager
except ImportError:
    from config import config
    from logger import logger
    from proxy_manager import proxy_manager


class TweetPublisherV2:
    """推文发布器 v2（使用X API v2和OAuth 1.0a）"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TweetPublisherV2, cls).__new__(cls)
            cls._instance._init_publisher()
        return cls._instance
    
    def _init_publisher(self):
        """初始化发布器"""
        # 从配置加载OAuth凭证
        self.consumer_key = config.get('api.x.consumer_key')
        self.consumer_secret = config.get('api.x.consumer_secret')
        self.access_token = config.get('api.x.access_token')
        self.access_token_secret = config.get('api.x.access_token_secret')
        
        # 验证密钥是否存在
        if not all([self.consumer_key, self.consumer_secret, self.access_token, self.access_token_secret]):
            logger.error("OAuth 1.0a密钥配置不完整")
            return
        
        # API端点
        self.api_base = "https://api.twitter.com/2"
        
        logger.info("推文发布器v2初始化完成")
    
    def _create_oauth_header(self, method: str, url: str, params: dict = None) -> str:
        """创建OAuth 1.0a认证头"""
        import time
        import random
        import urllib.parse
        
        # OAuth参数
        oauth_params = {
            'oauth_consumer_key': self.consumer_key,
            'oauth_nonce': str(random.getrandbits(64)),
            'oauth_signature_method': 'HMAC-SHA1',
            'oauth_timestamp': str(int(time.time())),
            'oauth_token': self.access_token,
            'oauth_version': '1.0'
        }
        
        # 合并所有参数
        all_params = {}
        if params:
            all_params.update(params)
        all_params.update(oauth_params)
        
        # 参数排序和编码
        encoded_params = []
        for key in sorted(all_params.keys()):
            encoded_key = urllib.parse.quote(str(key), safe='')
            encoded_value = urllib.parse.quote(str(all_params[key]), safe='')
            encoded_params.append(f"{encoded_key}={encoded_value}")
        
        parameter_string = '&'.join(encoded_params)
        
        # 创建签名基串
        encoded_url = urllib.parse.quote(url, safe='')
        signature_base_string = f"{method}&{encoded_url}&{urllib.parse.quote(parameter_string, safe='')}"
        
        # 创建签名密钥
        signing_key = f"{urllib.parse.quote(self.consumer_secret, safe='')}&{urllib.parse.quote(self.access_token_secret, safe='')}"
        
        # 计算签名
        signature = hmac.new(
            signing_key.encode('utf-8'),
            signature_base_string.encode('utf-8'),
            hashlib.sha1
        ).digest()
        
        oauth_signature = base64.b64encode(signature).decode('utf-8')
        oauth_params['oauth_signature'] = oauth_signature
        
        # 创建OAuth头
        oauth_header = 'OAuth '
        oauth_parts = []
        for key in sorted(oauth_params.keys()):
            encoded_key = urllib.parse.quote(str(key), safe='')
            encoded_value = urllib.parse.quote(str(oauth_params[key]), safe='')
            oauth_parts.append(f'{encoded_key}="{encoded_value}"')
        
        oauth_header += ', '.join(oauth_parts)
        return oauth_header
    
    def publish_tweet(self, text: str) -> Optional[Dict[str, Any]]:
        """使用X API v2发布推文"""
        if not text or len(text.strip()) == 0:
            logger.error("推文内容为空")
            return None
        
        # 检查推文长度
        if len(text) > 280:
            logger.warning(f"推文长度超过280字符: {len(text)}，将截断")
            text = text[:277] + "..."
        
        try:
            logger.info(f"发布推文 (API v2): {text[:50]}...")
            
            # API端点
            url = f"{self.api_base}/tweets"
            
            # 请求数据
            data = {
                "text": text
            }
            
            # 创建OAuth头
            headers = {
                'Authorization': self._create_oauth_header('POST', url),
                'Content-Type': 'application/json'
            }
            
            # 发送请求
            proxy_config = None
            if config.get('proxy.enabled'):
                proxy_info = proxy_manager.get_proxy_info()
                if proxy_info and proxy_info.get('enabled'):
                    proxy_config = {
                        'http': proxy_info.get('http_proxy'),
                        'https': proxy_info.get('https_proxy')
                    }
            
            response = requests.post(
                url,
                headers=headers,
                json=data,
                proxies=proxy_config,
                timeout=30
            )
            
            if response.status_code == 201:
                result = response.json()
                tweet_data = result.get('data', {})
                
                # 构建响应
                response_data = {
                    'id': tweet_data.get('id'),
                    'text': text,
                    'created_at': datetime.now().isoformat(),
                    'success': True,
                    'url': f"https://twitter.com/i/status/{tweet_data.get('id')}"
                }
                
                logger.info(f"✅ 推文发布成功 (API v2): {response_data['url']}")
                return response_data
            else:
                logger.error(f"❌ 发布失败 (API v2): {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"❌ 发布推文失败 (API v2): {e}")
            return None
    
    def get_user_info(self) -> Optional[Dict[str, Any]]:
        """获取认证用户信息"""
        try:
            url = f"{self.api_base}/users/me"
            
            # 创建OAuth头
            headers = {
                'Authorization': self._create_oauth_header('GET', url),
                'Content-Type': 'application/json'
            }
            
            # 发送请求
            proxy_config = None
            if config.get('proxy.enabled'):
                proxy_info = proxy_manager.get_proxy_info()
                if proxy_info and proxy_info.get('enabled'):
                    proxy_config = {
                        'http': proxy_info.get('http_proxy'),
                        'https': proxy_info.get('https_proxy')
                    }
            
            response = requests.get(
                url,
                headers=headers,
                proxies=proxy_config,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                user_data = result.get('data', {})
                return user_data
            else:
                logger.error(f"获取用户信息失败: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"获取用户信息失败: {e}")
            return None


# 创建单例实例
tweet_publisher_v2 = TweetPublisherV2()