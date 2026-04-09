"""
推文发布模块
使用OAuth 1.0a实现真实的推文发布功能
"""

import tweepy
from typing import Dict, Optional, Any
from datetime import datetime

try:
    from .config import config
    from .logger import logger
    from .proxy_manager import proxy_manager
except ImportError:
    from config import config
    from logger import logger
    from proxy_manager import proxy_manager


class TweetPublisher:
    """推文发布器（使用OAuth 1.0a）"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(TweetPublisher, cls).__new__(cls)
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
            self.client = None
            return
        
        # 初始化tweepy客户端
        self.client = None
        self._init_tweepy_client()
        
        logger.info("推文发布器初始化完成")
    
    def _init_tweepy_client(self):
        """初始化tweepy客户端"""
        try:
            # 创建OAuth 1.0a handler
            auth = tweepy.OAuth1UserHandler(
                consumer_key=self.consumer_key,
                consumer_secret=self.consumer_secret,
                access_token=self.access_token,
                access_token_secret=self.access_token_secret
            )
            
            # 创建API客户端
            self.client = tweepy.API(
                auth,
                wait_on_rate_limit=True,
                retry_count=3,
                retry_delay=5,
                timeout=30
            )
            
            # 测试连接
            self._test_connection()
            
        except Exception as e:
            logger.error(f"初始化tweepy客户端失败: {e}")
            self.client = None
    
    def _test_connection(self):
        """测试API连接"""
        try:
            # 获取用户信息测试连接
            user = self.client.verify_credentials()
            logger.info(f"✅ OAuth 1.0a连接测试成功: @{user.screen_name}")
            return True
        except Exception as e:
            logger.error(f"❌ OAuth 1.0a连接测试失败: {e}")
            return False
    
    def publish_tweet(self, text: str) -> Optional[Dict[str, Any]]:
        """发布推文（真实OAuth 1.0a）"""
        if not self.client:
            logger.error("发布器未初始化，无法发布推文")
            return None
        
        if not text or len(text.strip()) == 0:
            logger.error("推文内容为空")
            return None
        
        # 检查推文长度（X限制280字符）
        if len(text) > 280:
            logger.warning(f"推文长度超过280字符: {len(text)}，将截断")
            text = text[:277] + "..."
        
        try:
            logger.info(f"发布推文: {text[:50]}...")
            
            # 发布推文
            tweet = self.client.update_status(status=text)
            
            # 构建响应
            result = {
                'id': str(tweet.id),
                'text': tweet.text,
                'created_at': tweet.created_at.isoformat() if hasattr(tweet.created_at, 'isoformat') else str(tweet.created_at),
                'user_id': tweet.user.id,
                'username': tweet.user.screen_name,
                'success': True,
                'simulated': False,  # 标记为真实发布
                'url': f"https://twitter.com/{tweet.user.screen_name}/status/{tweet.id}"
            }
            
            logger.tweet_processed(result['id'], "推文发布（真实）")
            logger.info(f"✅ 推文发布成功: {result['url']}")
            
            return result
            
        except tweepy.TweepyException as e:
            logger.error(f"❌ 发布推文失败 (Tweepy异常): {e}")
            return None
        except Exception as e:
            logger.error(f"❌ 发布推文失败: {e}")
            return None
    
    def delete_tweet(self, tweet_id: str) -> bool:
        """删除推文"""
        if not self.client:
            logger.error("发布器未初始化，无法删除推文")
            return False
        
        try:
            logger.info(f"删除推文: {tweet_id}")
            
            # 删除推文
            self.client.destroy_status(tweet_id)
            
            logger.tweet_processed(tweet_id, "推文删除")
            logger.info(f"✅ 推文删除成功: {tweet_id}")
            
            return True
            
        except tweepy.TweepyException as e:
            logger.error(f"删除推文失败: {e}")
            return False
        except Exception as e:
            logger.error(f"删除推文失败: {e}")
            return False
    
    def get_user_info(self) -> Optional[Dict[str, Any]]:
        """获取当前认证用户信息"""
        if not self.client:
            return None
        
        try:
            user = self.client.verify_credentials()
            
            return {
                'id': user.id,
                'username': user.screen_name,
                'name': user.name,
                'followers_count': user.followers_count,
                'tweet_count': user.statuses_count,
                'profile_image_url': user.profile_image_url_https,
                'description': user.description
            }
            
        except Exception as e:
            logger.error(f"获取用户信息失败: {e}")
            return None
    
    def test_publish(self) -> bool:
        """测试发布功能"""
        try:
            logger.info("测试发布功能...")
            
            # 使用测试推文
            test_text = "测试推文来自X推文翻译系统 - 这是一条测试推文，请忽略。"
            
            result = self.publish_tweet(test_text)
            
            if result and result.get('success'):
                logger.info(f"✅ 发布测试成功: {result.get('id')}")
                
                # 如果是真实发布，删除测试推文
                if not result.get('simulated', True):
                    self.delete_tweet(result['id'])
                    logger.info("测试推文已删除")
                
                return True
            else:
                logger.warning("发布测试失败或使用模拟发布")
                return False
                
        except Exception as e:
            logger.error(f"发布测试异常: {e}")
            return False


# 全局发布器实例
tweet_publisher = TweetPublisher()


if __name__ == "__main__":
    # 测试发布器
    print("测试推文发布器...")
    
    # 测试连接
    print("\n1. 测试OAuth 1.0a连接...")
    if tweet_publisher.client:
        print("✅ tweepy客户端初始化成功")
        
        # 获取用户信息
        user_info = tweet_publisher.get_user_info()
        if user_info:
            print(f"✅ 用户信息获取成功:")
            print(f"   用户名: @{user_info['username']}")
            print(f"   名称: {user_info['name']}")
            print(f"   粉丝数: {user_info['followers_count']:,}")
        else:
            print("❌ 用户信息获取失败")
    else:
        print("❌ tweepy客户端初始化失败")
        print("可能的原因:")
        print("1. OAuth凭证无效")
        print("2. 网络连接问题")
        print("3. API限制")
    
    # 测试发布
    print("\n2. 测试发布功能...")
    test_result = tweet_publisher.test_publish()
    if test_result:
        print("✅ 发布测试通过")
    else:
        print("⚠️ 发布测试失败或使用模拟发布")
    
    print("\n测试完成！")