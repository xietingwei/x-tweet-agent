"""
X API客户端模块
负责与X平台的API交互
"""

import os
import json
import time
from typing import Dict, List, Optional, Any
from datetime import datetime

try:
    from .config import config
    from .logger import logger
    from .proxy_manager import proxy_manager
except ImportError:
    from config import config
    from logger import logger
    from proxy_manager import proxy_manager


class XClient:
    """X API客户端"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(XClient, cls).__new__(cls)
            cls._instance._init_client()
        return cls._instance
    
    def _init_client(self):
        """初始化客户端"""
        self.base_url = "https://api.twitter.com/2"
        self.session = proxy_manager.session
        
        # 从环境变量或配置加载密钥
        self._load_credentials()
        
        # 请求头
        self.headers = {
            'Authorization': f'Bearer {self.bearer_token}',
            'Content-Type': 'application/json',
        }
        
        # OAuth 1.0a 配置（用于发布推文）
        self.oauth_credentials = {
            'consumer_key': self.consumer_key,
            'consumer_secret': self.consumer_secret,
            'access_token': self.access_token,
            'access_token_secret': self.access_token_secret
        }
        
        logger.info("X API客户端初始化完成")
    
    def _load_credentials(self):
        """加载API凭证"""
        # 从配置加载API凭证
        self.bearer_token = config.get('api.x.bearer_token')
        self.consumer_key = config.get('api.x.consumer_key')
        self.consumer_secret = config.get('api.x.consumer_secret')
        self.access_token = config.get('api.x.access_token')
        self.access_token_secret = config.get('api.x.access_token_secret')
        
        # 验证必要的凭证
        if not self.bearer_token:
            logger.error("X API Bearer Token未配置")
            raise ValueError("X API Bearer Token未配置")
        
        logger.info("X API凭证已加载")
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """发送HTTP请求"""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        
        # 合并请求头
        headers = self.headers.copy()
        if 'headers' in kwargs:
            headers.update(kwargs.pop('headers'))
        
        logger.api_call("X API", f"{method} {endpoint}")
        
        try:
            response = self.session.request(
                method=method,
                url=url,
                headers=headers,
                **kwargs
            )
            response.raise_for_status()
            
            data = response.json()
            return data
            
        except Exception as e:
            logger.error(f"X API请求失败: {method} {endpoint} - {e}")
            raise
    
    def get_user_info(self, username: str) -> Optional[Dict[str, Any]]:
        """获取用户信息"""
        try:
            data = self._make_request(
                'GET',
                f'/users/by/username/{username}',
                params={
                    'user.fields': 'id,name,username,description,profile_image_url,public_metrics,verified'
                }
            )
            
            if 'data' not in data:
                logger.warning(f"未找到用户: {username}")
                return None
            
            user_data = data['data']
            metrics = user_data.get('public_metrics', {})
            
            result = {
                'id': user_data.get('id'),
                'username': user_data.get('username'),
                'name': user_data.get('name'),
                'description': user_data.get('description', ''),
                'profile_image_url': user_data.get('profile_image_url'),
                'followers_count': metrics.get('followers_count', 0),
                'tweet_count': metrics.get('tweet_count', 0),
                'verified': user_data.get('verified', False),
                'last_updated': datetime.now().isoformat()
            }
            
            logger.tweet_processed(username, "用户信息获取")
            return result
            
        except Exception as e:
            logger.error(f"获取用户信息失败: {username} - {e}")
            return None
    
    def get_user_tweets(self, user_id: str, max_results: int = 10, exclude_types: list = None) -> List[Dict[str, Any]]:
        """获取用户推文

        Args:
            user_id: 用户ID
            max_results: 获取的最大推文数（5-100）
            exclude_types: 排除的推文类型列表，可选值：'retweeted', 'replied_to', 'quoted'

        Returns:
            推文列表，包含完整推文数据
        """
        try:
            # X API v2要求max_results在5-100之间
            if max_results < 5:
                max_results = 5
            elif max_results > 100:
                max_results = 100

            # 请求更多字段以识别推文类型
            data = self._make_request(
                'GET',
                f'/users/{user_id}/tweets',
                params={
                    'max_results': max_results,
                    'tweet.fields': 'id,text,created_at,public_metrics,lang,referenced_tweets,source,in_reply_to_user_id,possibly_sensitive'
                    # 不在API层面排除，在客户端进行精确过滤
                }
            )

            tweets = []
            if 'data' in data:
                logger.debug(f"API返回 {len(data['data'])} 条推文数据")
                for tweet_data in data['data']:
                    tweet = {
                        'id': tweet_data.get('id'),
                        'text': tweet_data.get('text', ''),
                        'created_at': tweet_data.get('created_at'),
                        'metrics': tweet_data.get('public_metrics', {}),
                        'lang': self._detect_language(tweet_data.get('text', '')),
                        'referenced_tweets': tweet_data.get('referenced_tweets', []),
                        'in_reply_to_user_id': tweet_data.get('in_reply_to_user_id'),
                        'source': tweet_data.get('source', ''),
                        'possibly_sensitive': tweet_data.get('possibly_sensitive', False)
                    }

                    # 判断推文类型
                    tweet_type = self._get_tweet_type(tweet_data)
                    tweet['tweet_type'] = tweet_type

                    # 如果指定了排除类型，检查是否应该排除
                    if exclude_types and tweet_type in exclude_types:
                        logger.debug(f"排除{tweet_type}类型推文: {tweet['id']}")
                        continue

                    tweets.append(tweet)
                    logger.debug(f"推文 {tweet['id']} [{tweet_type}]: {tweet['text'][:50]}...")
            else:
                logger.warning(f"API返回数据中没有'data'字段: {data}")

            logger.tweet_processed(user_id, f"获取{len(tweets)}条推文")
            return tweets

        except Exception as e:
            logger.error(f"获取用户推文失败: {user_id} - {e}")
            return []

    def _get_tweet_type(self, tweet_data: Dict[str, Any]) -> str:
        """判断推文类型

        Returns:
            'original': 原创推文
            'retweeted': 转发推文
            'replied_to': 回复推文
            'quoted': 引用推文
        """
        # 检查referenced_tweets字段
        referenced_tweets = tweet_data.get('referenced_tweets', [])

        for ref_tweet in referenced_tweets:
            ref_type = ref_tweet.get('type', '')
            if ref_type == 'retweeted':
                return 'retweeted'
            elif ref_type == 'replied_to':
                return 'replied_to'
            elif ref_type == 'quoted':
                return 'quoted'

        # 检查是否为回复（通过in_reply_to_user_id字段）
        if tweet_data.get('in_reply_to_user_id'):
            return 'replied_to'

        # 检查是否为转发（文本以"RT @"开头）
        text = tweet_data.get('text', '')
        if text.startswith('RT @') or text.startswith('RT '):
            return 'retweeted'

        # 默认为原创推文
        return 'original'
    
    def get_latest_tweet(self, username: str) -> Optional[Dict[str, Any]]:
        """获取最新一条原创推文（排除转发、回复、引用）

        只返回博主的原创推文，排除：
        - 转发推文 (retweets)
        - 回复推文 (replies)
        - 引用推文 (quotes)
        - 对原推文的补充说明

        Args:
            username: X用户名

        Returns:
            最新原创推文信息，如果没有符合条件的推文则返回None
        """
        try:
            # 先获取用户ID
            user_info = self.get_user_info(username)
            if not user_info or 'id' not in user_info:
                logger.warning(f"无法获取用户信息: {username}")
                return None

            logger.info(f"开始获取 {username} 的最新原创推文...")

            # 获取更多推文以便筛选（获取15条以确保能找到原创推文）
            tweets = self.get_user_tweets(
                user_info['id'],
                max_results=15,
                exclude_types=['retweeted', 'replied_to', 'quoted']
            )

            if not tweets:
                logger.warning(f"用户 {username} 没有推文或所有推文都被排除")
                return None

            # 遍历推文，找到第一条原创推文
            original_tweet = None
            for tweet in tweets:
                tweet_type = tweet.get('tweet_type', 'original')
                tweet_id = tweet.get('id', '未知')
                text_preview = tweet.get('text', '')[:50]

                if tweet_type == 'original':
                    # 额外检查是否为对原推文的补充（文本以补充说明开头）
                    text = tweet.get('text', '').strip()
                    if (text.lower().startswith('update:') or
                        text.lower().startswith('补充:') or
                        text.lower().startswith('补充说明:') or
                        'https://t.co/' in text and len(text) < 30):  # 可能是纯链接的补充
                        logger.debug(f"跳过补充说明推文: {tweet_id} - {text_preview}...")
                        continue

                    original_tweet = tweet
                    logger.info(f"找到原创推文 [{tweet_type}]: {tweet_id} - {text_preview}...")
                    break
                else:
                    logger.debug(f"跳过{tweet_type}类型推文: {tweet_id} - {text_preview}...")

            if not original_tweet:
                logger.warning(f"在获取的{len(tweets)}条推文中未找到原创推文")
                return None

            # 构建返回结果
            result = {
                'tweet_id': original_tweet['id'],
                'text': original_tweet['text'],
                'created_at': original_tweet['created_at'],
                'user_id': user_info['id'],
                'username': username,
                'metrics': original_tweet['metrics'],
                'lang': original_tweet.get('lang', 'en'),
                'tweet_type': original_tweet.get('tweet_type', 'original')
            }

            logger.tweet_processed(original_tweet['id'], "获取最新原创推文")
            logger.info(f"✅ 成功获取 {username} 的最新原创推文: {result['text'][:80]}...")
            return result

        except Exception as e:
            logger.error(f"获取最新原创推文失败: {username} - {e}")
            return None
    
    def post_tweet(self, text: str) -> Optional[Dict[str, Any]]:
        """发布推文（使用OAuth 1.0a认证）"""
        try:
            logger.info(f"准备发布推文: {text[:50]}...")
            
            # 使用X API v2进行发布（解决Tweepy 404问题）
            try:
                # 尝试导入新的发布器
                try:
                    from .tweet_publisher_v2 import tweet_publisher_v2
                except ImportError:
                    # 尝试绝对导入
                    from tweet_publisher_v2 import tweet_publisher_v2
                
                if tweet_publisher_v2:
                    logger.info("使用X API v2发布")
                    result = tweet_publisher_v2.publish_tweet(text)
                    if result:
                        logger.info(f"✅ 推文发布成功 (API v2): {result.get('id', '未知ID')}")
                        # 返回标准化的响应
                        return {
                            'success': True,
                            'id': result.get('id'),
                            'text': result.get('text'),
                            'created_at': result.get('created_at'),
                            'url': result.get('url', '')
                        }
                    else:
                        logger.error("❌ API v2发布失败，返回None")
                        return None
                else:
                    logger.error("❌ API v2发布器未初始化，无法发布")
                    return None
            except ImportError as e:
                logger.error(f"❌ tweet_publisher_v2模块导入失败: {e}")
                # 回退到旧的发布器
                logger.info("尝试使用旧的tweepy发布器...")
                return self._fallback_publish(text)
            except Exception as e:
                logger.error(f"❌ 发布异常: {e}")
                return None
            
        except Exception as e:
            logger.error(f"❌ 发布推文失败: {e}")
            return None
    
    def _fallback_publish(self, text: str) -> Optional[Dict[str, Any]]:
        """回退发布方法（使用旧的tweepy）"""
        try:
            from .tweet_publisher import tweet_publisher
            
            if tweet_publisher and hasattr(tweet_publisher, 'client') and tweet_publisher.client:
                logger.info("使用回退方法（tweepy）发布")
                result = tweet_publisher.publish_tweet(text)
                if result:
                    logger.info(f"✅ 推文发布成功（回退）: {result.get('id', '未知ID')}")
                    return {
                        'success': True,
                        'id': result.get('id'),
                        'text': result.get('text'),
                        'created_at': result.get('created_at'),
                        'url': result.get('url', '')
                    }
            return None
        except Exception as e:
            logger.error(f"回退发布失败: {e}")
            return None
    
    def _detect_language(self, text: str) -> str:
        """简单检测语言（实际应该使用语言检测库）"""
        # 简单实现：检查是否包含中文字符
        import re
        if re.search(r'[\u4e00-\u9fff]', text):
            return 'zh'
        return 'en'
    
    def test_connection(self) -> bool:
        """测试API连接"""
        try:
            logger.info("测试X API连接...")
            
            # 使用一个简单的API端点测试
            data = self._make_request(
                'GET',
                '/users/by/username/Twitter',
                params={'user.fields': 'id'}
            )
            
            if 'data' in data and data['data'].get('id'):
                logger.info("✅ X API连接测试成功")
                return True
            else:
                logger.warning("X API连接测试返回异常数据")
                return False
                
        except Exception as e:
            logger.error(f"❌ X API连接测试失败: {e}")
            return False


# 全局X客户端实例
x_client = XClient()


if __name__ == "__main__":
    # 测试X API客户端
    print("测试X API客户端...")
    
    # 测试连接
    if x_client.test_connection():
        print("✅ X API连接正常")
    else:
        print("❌ X API连接失败")
        print("注意：如果使用代理，请确保代理服务正在运行")
    
    # 测试获取用户信息
    print("\n测试获取用户信息...")
    user_info = x_client.get_user_info("WatcherGuru")
    if user_info:
        print(f"✅ 用户信息获取成功:")
        print(f"   用户名: {user_info['username']}")
        print(f"   名称: {user_info['name']}")
        print(f"   粉丝数: {user_info['followers_count']}")
        print(f"   推文数: {user_info['tweet_count']}")
    else:
        print("❌ 用户信息获取失败")
    
    # 测试获取最新推文
    print("\n测试获取最新推文...")
    latest_tweet = x_client.get_latest_tweet("WatcherGuru")
    if latest_tweet:
        print(f"✅ 最新推文获取成功:")
        print(f"   推文ID: {latest_tweet['tweet_id']}")
        print(f"   内容: {latest_tweet['text'][:100]}...")
        print(f"   时间: {latest_tweet['created_at']}")
    else:
        print("❌ 最新推文获取失败（可能用户没有推文或API限制）")
    
    print("\n测试完成！")