"""
翻译模块
使用DeepSeek API进行文本翻译
"""

import time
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


class Translator:
    """DeepSeek翻译器"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Translator, cls).__new__(cls)
            cls._instance._init_translator()
        return cls._instance
    
    def _init_translator(self):
        """初始化翻译器"""
        self.base_url = config.get('api.deepseek.base_url', 'https://api.deepseek.com')
        self.api_key = "sk-6df25416991c4aa088d1eb5ef7937431"  # 从安全存储加载
        self.model = config.get('api.deepseek.model', 'deepseek-chat')
        self.max_tokens = config.get('api.deepseek.max_tokens', 2000)
        
        self.session = proxy_manager.session
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
        }
        
        # 翻译缓存（避免重复翻译相同内容）
        self.cache = {}
        self.cache_size = 100
        
        logger.info("DeepSeek翻译器初始化完成")
    
    def translate(self, text: str, source_lang: str = 'auto', target_lang: str = 'zh') -> str:
        """翻译文本"""
        if not text or len(text.strip()) == 0:
            return text
        
        # 检查缓存
        cache_key = f"{text}_{source_lang}_{target_lang}"
        if cache_key in self.cache:
            logger.info(f"使用缓存翻译: {text[:50]}...")
            return self.cache[cache_key]
        
        try:
            logger.api_call("DeepSeek API", f"翻译 {len(text)} 字符")
            
            # 构建提示词
            prompt = self._build_translation_prompt(text, source_lang, target_lang)
            
            # 准备请求数据
            data = {
                'model': self.model,
                'messages': [
                    {
                        'role': 'system',
                        'content': '你是一位专业的金融科技内容创作者，擅长将英文内容自然改写为专业的中文内容，确保结果看起来像真实人类创作的专业推文，避免AI生成的典型痕迹。'
                    },
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ],
                'max_tokens': self.max_tokens,
                'temperature': 0.4,  # 适中的温度以平衡一致性和多样性
                'stream': False
            }
            
            # 发送请求
            response = self.session.post(
                f'{self.base_url}/chat/completions',
                headers=self.headers,
                json=data,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            
            # 提取翻译结果
            if 'choices' in result and len(result['choices']) > 0:
                translated_text = result['choices'][0]['message']['content'].strip()
                
                # 清理可能的标记
                translated_text = self._clean_translation(translated_text)
                
                # 更新缓存
                self._update_cache(cache_key, translated_text)
                
                logger.tweet_processed("translation", f"翻译完成: {len(text)} -> {len(translated_text)} 字符")
                return translated_text
            else:
                raise ValueError("API响应中没有翻译结果")
                
        except Exception as e:
            logger.error(f"翻译失败: {e}")
            
            # 失败时返回原始文本
            logger.warning(f"翻译失败，返回原始文本: {text[:100]}...")
            return text
    
    def _build_translation_prompt(self, text: str, source_lang: str, target_lang: str) -> str:
        """构建本地化改写提示词"""
        lang_names = {
            'en': '英语',
            'zh': '中文',
            'ja': '日语',
            'ko': '韩语',
            'es': '西班牙语',
            'fr': '法语',
            'de': '德语',
            'auto': '自动检测'
        }

        source_name = lang_names.get(source_lang, source_lang)
        target_name = lang_names.get(target_lang, target_lang)

        prompt = f"""你是一位专业的金融科技内容创作者，精通{source_name}和{target_name}。请将以下{source_name}推文进行专业本地化改写，使其在{target_name}语境中自然流畅，看起来像真实人类创作的原创内容：

原文：
"{text}"

【核心改写原则】
1. 理解核心：准确把握原文的**核心信息、重要观点和情感基调**
2. 自然表达：用{target_name}专业而自然地重新表达，避免翻译腔
3. 风格适配：根据原文主题（金融、科技、市场分析等）调整专业程度

【内容处理指南】
1. 话题标签：
   - 重要专业标签（如 #Bitcoin、#AI、#Blockchain）保留原名或通用译名
   - 通用标签（如 #news、#breaking）可适当翻译
   - 添加标签要自然，不要过多堆砌，1-3个相关标签即可

2. 提及和链接：
   - @用户名 和 http/https链接 原样保留
   - 转发推文（以"RT @"开头）去除"RT @用户名："前缀，直接呈现核心内容

3. 专业术语：
   - 金融、科技等专业术语使用行业通用译名
   - 人名、地名、品牌名使用公认译名或保留原名
   - 数字、日期、货币单位按{target_name}规范格式显示

4. 表达风格：
   - 保持专业但不生硬，自然但不随意
   - 避免过度口语化（如过多使用"啦"、"哦"等语气词）
   - 表情符号使用要克制，仅在确实增强表达时使用

【改写要求】
1. 句式重构：根据{target_name}表达习惯调整句子结构，但保持原意
2. 专业准确：确保金融/科技类内容的准确性
3. 语气匹配：保持原文的专业程度（分析性、新闻性、评论性等）
4. 自然流畅：读起来像母语者自然书写的专业内容
5. 去除AI痕迹：避免典型的AI生成特征（过度热情、堆砌符号、不自然的口语化）

【输出规范】
- 只返回改写后的{target_name}文本，不要任何额外说明
- 文本格式：纯文本，可以直接作为推文发布
- 确保内容看起来像专业领域人士的真实分享

目标：创作看起来像真实专业人士在X平台分享的{target_name}内容。"""

        return prompt
    
    def _clean_translation(self, text: str) -> str:
        """清理翻译结果"""
        # 移除可能的引号
        if text.startswith('"') and text.endswith('"'):
            text = text[1:-1]
        elif text.startswith('"'):
            text = text[1:]
        elif text.endswith('"'):
            text = text[:-1]
        
        # 移除可能的"翻译："前缀
        prefixes = ['翻译：', '翻译:', 'Translation: ', 'Translated: ']
        for prefix in prefixes:
            if text.startswith(prefix):
                text = text[len(prefix):].strip()
        
        return text.strip()
    
    def _update_cache(self, key: str, value: str):
        """更新缓存"""
        # 限制缓存大小
        if len(self.cache) >= self.cache_size:
            # 移除最旧的条目
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]
        
        self.cache[key] = value
    
    def batch_translate(self, texts: list, source_lang: str = 'auto', target_lang: str = 'zh') -> list:
        """批量翻译"""
        results = []
        
        for i, text in enumerate(texts):
            try:
                translated = self.translate(text, source_lang, target_lang)
                results.append(translated)
                
                # 避免API限流
                if i < len(texts) - 1:
                    time.sleep(0.5)  # 500ms间隔
                    
            except Exception as e:
                logger.error(f"批量翻译第{i+1}条失败: {e}")
                results.append(text)  # 失败时返回原文
        
        return results
    
    def detect_language(self, text: str) -> str:
        """检测文本语言（简化版）"""
        # 简单实现：检查字符范围
        import re
        
        # 检查中文字符
        if re.search(r'[\u4e00-\u9fff]', text):
            return 'zh'
        
        # 检查日文字符
        if re.search(r'[\u3040-\u309f\u30a0-\u30ff]', text):  # 平假名和片假名
            return 'ja'
        
        # 检查韩文字符
        if re.search(r'[\uac00-\ud7af]', text):
            return 'ko'
        
        # 默认英语
        return 'en'
    
    def test_connection(self) -> bool:
        """测试API连接"""
        try:
            logger.info("测试DeepSeek API连接...")
            
            # 使用一个简单的翻译测试
            test_text = "Hello, world!"
            translated = self.translate(test_text, 'en', 'zh')
            
            if translated and translated != test_text:
                logger.info(f"✅ DeepSeek API连接测试成功")
                logger.info(f"   测试翻译: '{test_text}' -> '{translated}'")
                return True
            else:
                logger.warning("DeepSeek API连接测试返回异常结果")
                return False
                
        except Exception as e:
            logger.error(f"❌ DeepSeek API连接测试失败: {e}")
            return False


# 全局翻译器实例
translator = Translator()


if __name__ == "__main__":
    # 测试翻译器
    print("测试DeepSeek翻译器...")
    
    # 测试连接
    if translator.test_connection():
        print("✅ DeepSeek API连接正常")
    else:
        print("❌ DeepSeek API连接失败")
        print("注意：如果使用代理，请确保代理服务正在运行")
    
    # 测试翻译
    print("\n测试翻译功能...")
    test_texts = [
        "Bitcoin is breaking new all-time highs!",
        "The stock market shows strong bullish momentum.",
        "AI technology is revolutionizing every industry."
    ]
    
    for i, text in enumerate(test_texts):
        print(f"\n原文 {i+1}: {text}")
        translated = translator.translate(text)
        print(f"翻译 {i+1}: {translated}")
    
    # 测试批量翻译
    print("\n测试批量翻译...")
    batch_results = translator.batch_translate(test_texts)
    for i, result in enumerate(batch_results):
        print(f"批量翻译 {i+1}: {result[:50]}...")
    
    # 测试语言检测
    print("\n测试语言检测...")
    test_lang_texts = [
        "Hello world",
        "你好世界",
        "こんにちは世界",
        "안녕하세요 세계"
    ]
    
    for text in test_lang_texts:
        lang = translator.detect_language(text)
        print(f"'{text[:10]}...' -> 检测语言: {lang}")
    
    print("\n测试完成！")