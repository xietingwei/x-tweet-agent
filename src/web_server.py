"""
极简Web服务器
"""

import json
import threading
import time
from datetime import datetime
from typing import Dict, Any
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse

try:
    from .config import config
    from .logger import logger
    from .scheduler import scheduler
    from .storage import db
    from .x_client import x_client
except ImportError:
    from config import config
    from logger import logger
    from scheduler import scheduler
    from storage import db
    from x_client import x_client


class WebHandler(BaseHTTPRequestHandler):
    """Web请求处理器"""
    
    def _send_json(self, data: Dict[str, Any], status_code: int = 200):
        """发送JSON响应"""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def _send_html(self, html: str):
        """发送HTML响应"""
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))
    
    def do_GET(self):
        """处理GET请求"""
        path = self.path.split('?')[0]
        
        if path == '/':
            self._serve_index()
        elif path == '/api/status':
            self._api_status()
        elif path == '/api/blogger/info':
            self._api_blogger_info()
        elif path == '/api/tweets':
            self._api_tweets()
        elif path == '/api/stats':
            self._api_stats()
        elif path == '/api/scheduler/status':
            self._api_scheduler_status()
        else:
            self._send_json({"error": "Not Found"}, 404)
    
    def do_POST(self):
        """处理POST请求"""
        path = self.path.split('?')[0]
        
        if path == '/api/scheduler/start':
            self._api_scheduler_start()
        elif path == '/api/scheduler/stop':
            self._api_scheduler_stop()
        elif path == '/api/scheduler/execute':
            self._api_scheduler_execute()
        elif path.startswith('/api/tweet/') and path.endswith('/publish'):
            tweet_id = path.split('/')[3]
            self._api_publish_tweet(tweet_id)
        elif path.startswith('/api/tweet/') and path.endswith('/delete'):
            tweet_id = path.split('/')[3]
            self._api_delete_tweet(tweet_id)
        else:
            self._send_json({"error": "Not Found"}, 404)
    
    def _serve_index(self):
        """提供首页"""
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>X推文翻译系统</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                h1 { color: #333; }
                .section { margin: 20px 0; padding: 15px; background: #f5f5f5; border-radius: 5px; }
                .controls { margin: 10px 0; }
                input, button { padding: 8px; margin: 5px; }
                button { background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; }
                .btn-start { background: #28a745; }
                .btn-stop { background: #dc3545; }
                .tweet { padding: 10px; border: 1px solid #ddd; margin: 5px 0; background: white; }
            </style>
        </head>
        <body>
            <h1>🐦 X推文翻译系统</h1>
            
            <div class="section">
                <h2>博主信息</h2>
                <div id="blogger-info">加载中...</div>
            </div>
            
            <div class="section">
                <h2>控制面板</h2>
                <div id="scheduler-status">加载中...</div>
                <div class="controls">
                    <input type="text" id="blogger-input" value="WatcherGuru">
                    <button onclick="updateBlogger()">更改博主</button>
                    <input type="number" id="interval-input" value="60" min="10">
                    <button onclick="updateInterval()">修改间隔</button>
                </div>
                <div class="controls">
                    <button class="btn-start" onclick="startScheduler()" id="start-btn">开始任务</button>
                    <button class="btn-stop" onclick="stopScheduler()" id="stop-btn" disabled>停止任务</button>
                    <button onclick="executeNow()">立即执行</button>
                </div>
            </div>
            
            <div class="section">
                <h2>推文列表</h2>
                <div id="tweets-list">加载中...</div>
            </div>
            
            <div class="section">
                <h2>统计信息</h2>
                <div id="stats">加载中...</div>
            </div>
            
            <script>
                async function loadAllData() {
                    try {
                        await loadBloggerInfo();
                        await loadSchedulerStatus();
                        await loadTweets();
                        await loadStats();
                    } catch(e) {
                        console.error(e);
                    }
                }
                
                async function loadBloggerInfo() {
                    const res = await fetch('/api/blogger/info');
                    const data = await res.json();
                    document.getElementById('blogger-info').innerHTML = `
                        <p><strong>${data.name}</strong> (@${data.username})</p>
                        <p>粉丝: ${data.followers_count} | 推文: ${data.tweet_count}</p>
                    `;
                }
                
                async function loadSchedulerStatus() {
                    const res = await fetch('/api/scheduler/status');
                    const data = await res.json();
                    const isRunning = data.running;
                    document.getElementById('start-btn').disabled = isRunning;
                    document.getElementById('stop-btn').disabled = !isRunning;
                    document.getElementById('scheduler-status').innerHTML = `
                        <p>状态: ${isRunning ? '运行中' : '已停止'}</p>
                        <p>博主: ${data.current_blogger} | 间隔: ${data.interval}秒</p>
                    `;
                }
                
                async function loadTweets() {
                    const res = await fetch('/api/tweets?limit=5');
                    const tweets = await res.json();
                    let html = '';
                    tweets.forEach(tweet => {
                        html += `
                            <div class="tweet">
                                <p><strong>原文:</strong> ${tweet.original_text || ''}</p>
                                <p><strong>翻译:</strong> ${tweet.translated_text || ''}</p>
                                <p>状态: ${tweet.status} | ID: ${tweet.tweet_id}</p>
                                ${tweet.status === 'pending' ? 
                                    `<button onclick="publishTweet('${tweet.tweet_id}')">发布</button>` : ''}
                            </div>
                        `;
                    });
                    document.getElementById('tweets-list').innerHTML = html || '<p>暂无推文</p>';
                }
                
                async function loadStats() {
                    const res = await fetch('/api/stats');
                    const stats = await res.json();
                    document.getElementById('stats').innerHTML = `
                        <p>总推文: ${stats.total || 0} | 待发布: ${stats.pending || 0}</p>
                        <p>已发布: ${stats.published || 0} | 已删除: ${stats.deleted || 0}</p>
                    `;
                }
                
                async function startScheduler() {
                    const res = await fetch('/api/scheduler/start', { method: 'POST' });
                    const data = await res.json();
                    alert(data.message);
                    await loadSchedulerStatus();
                }
                
                async function stopScheduler() {
                    const res = await fetch('/api/scheduler/stop', { method: 'POST' });
                    const data = await res.json();
                    alert(data.message);
                    await loadSchedulerStatus();
                }
                
                async function executeNow() {
                    const res = await fetch('/api/scheduler/execute', { method: 'POST' });
                    const data = await res.json();
                    alert(data.message);
                }
                
                async function updateBlogger() {
                    const blogger = document.getElementById('blogger-input').value;
                    const res = await fetch('/api/scheduler/blogger', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ blogger })
                    });
                    const data = await res.json();
                    alert(data.message);
                    await loadBloggerInfo();
                    await loadSchedulerStatus();
                }
                
                async function updateInterval() {
                    const interval = parseInt(document.getElementById('interval-input').value);
                    const res = await fetch('/api/scheduler/interval', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ interval })
                    });
                    const data = await res.json();
                    alert(data.message);
                    await loadSchedulerStatus();
                }
                
                async function publishTweet(tweetId) {
                    const res = await fetch(`/api/tweet/${tweetId}/publish`, { method: 'POST' });
                    const data = await res.json();
                    alert(data.message);
                    await loadTweets();
                    await loadStats();
                }
                
                // 初始加载
                document.addEventListener('DOMContentLoaded', function() {
                    loadAllData();
                    setInterval(loadAllData, 5000);
                });
            </script>
        </body>
        </html>
        """
        self._send_html(html)
    
    # API方法
    def _api_status(self):
        try:
            scheduler_status = scheduler.get_status()
            stats = db.get_stats()
            self._send_json({
                "system": "X推文翻译系统",
                "scheduler": scheduler_status,
                "stats": stats,
                "time": datetime.now().isoformat()
            })
        except Exception as e:
            self._send_json({"error": str(e)}, 500)
    
    def _api_blogger_info(self):
        try:
            blogger = config.get_current_blogger()
            blogger_info = x_client.get_user_info(blogger)
            if not blogger_info:
                blogger_info = db.get_blogger(blogger) or {"error": "博主信息未找到"}
            self._send_json(blogger_info)
        except Exception as e:
            self._send_json({"error": str(e)}, 500)
    
    def _api_tweets(self):
        try:
            parsed = urllib.parse.urlparse(self.path)
            query = urllib.parse.parse_qs(parsed.query)
            limit = int(query.get('limit', [5])[0])
            tweets = db.get_tweets(limit=limit)
            self._send_json(tweets)
        except Exception as e:
            self._send_json({"error": str(e)}, 500)
    
    def _api_stats(self):
        try:
            stats = db.get_stats()
            self._send_json(stats)
        except Exception as e:
            self._send_json({"error": str(e)}, 500)
    
    def _api_scheduler_status(self):
        try:
            self._send_json(scheduler.get_status())
        except Exception as e:
            self._send_json({"error": str(e)}, 500)
    
    def _api_scheduler_start(self):
        try:
            success = scheduler.start()
            self._send_json({
                "success": success,
                "message": "调度器已启动" if success else "调度器启动失败"
            })
        except Exception as e:
            self._send_json({"error": str(e)}, 500)
    
    def _api_scheduler_stop(self):
        try:
            success = scheduler.stop()
            self._send_json({
                "success": success,
                "message": "调度器已停止" if success else "调度器停止失败"
            })
        except Exception as e:
            self._send_json({"error": str(e)}, 500)
    
    def _api_scheduler_execute(self):
        try:
            success = scheduler.execute_now()
            self._send_json({
                "success": success,
                "message": "任务已触发执行" if success else "任务执行失败"
            })
        except Exception as e:
            self._send_json({"error": str(e)}, 500)
    
    def _api_publish_tweet(self, tweet_id):
        try:
            tweet = db.get_tweet(tweet_id)
            if not tweet:
                self._send_json({"success": False, "message": "推文未找到"}, 404)
                return
            
            if tweet['status'] == 'published':
                self._send_json({"success": False, "message": "推文已发布"})
                return
            
            result = x_client.post_tweet(tweet['translated_text'])
            if result and result.get('success'):
                db.update_tweet_status(tweet_id, 'published')
                self._send_json({
                    "success": True,
                    "message": "推文发布成功",
                    "tweet_id": result.get('id', ''),
                    "url": result.get('url', '')
                })
            else:
                self._send_json({"success": False, "message": "发布失败"})
        except Exception as e:
            self._send_json({"error": str(e)}, 500)
    
    def _api_delete_tweet(self, tweet_id):
        try:
            tweet = db.get_tweet(tweet_id)
            if not tweet:
                self._send_json({"success": False, "message": "推文未找到"}, 404)
                return
            
            if tweet['status'] == 'deleted':
                self._send_json({"success": False, "message": "推文已删除"})
                return
            
            success = db.update_tweet_status(tweet_id, 'deleted')
            self._send_json({
                "success": success,
                "message": "推文已删除" if success else "删除失败"
            })
        except Exception as e:
            self._send_json({"error": str(e)}, 500)


class WebServer:
    """Web服务器"""
    
    def __init__(self):
        self.host = config.get_ui_config()["host"]
        self.port = config.get_ui_config()["port"]
        self.server = None
        self.thread = None
    
    def start(self):
        """启动服务器"""
        self.server = HTTPServer((self.host, self.port), WebHandler)
        
        def run():
            logger.info(f"✅ Web服务器已启动: http://{self.host}:{self.port}")
            self.server.serve_forever()
        
        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()
        time.sleep(1)  # 等待服务器启动
    
    def stop(self):
        """停止服务器"""
        if self.server:
            self.server.shutdown()
            logger.info("✅ Web服务器已停止")


# 全局实例
web_server = WebServer()


def start_web_server():
    """启动Web服务器"""
    web_server.start()


def stop_web_server():
    """停止Web服务器"""
    web_server.stop()


if __name__ == "__main__":
    # 测试服务器
    print("启动Web服务器...")
    web_server.start()
    print(f"访问: http://{config.get_ui_config()['host']}:{config.get_ui_config()['port']}")
    print("按Ctrl+C停止")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        web_server.stop()