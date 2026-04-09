// Web UI JavaScript 功能

// 全局状态
let currentBlogger = 'WatcherGuru';
let currentInterval = 60;
let isSchedulerRunning = false;

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    loadInitialData();
    // 每3秒刷新数据
    setInterval(refreshData, 3000);
});

// 加载初始数据
async function loadInitialData() {
    try {
        await loadBloggerInfo();
        await loadSchedulerStatus();
        await loadTweets();
        await loadStats();
    } catch (error) {
        showNotification('加载数据失败: ' + error, 'error');
    }
}

// 刷新数据
async function refreshData() {
    try {
        await loadSchedulerStatus();
        await loadTweets();
        await loadStats();
    } catch (error) {
        // 静默失败
    }
}

// 加载博主信息
async function loadBloggerInfo() {
    try {
        const response = await fetch('/api/blogger/info');
        if (!response.ok) throw new Error('获取博主信息失败');
        
        const data = await response.json();
        
        const html = `
            <div class="blogger-info">
                <div class="blogger-header">
                    <div class="blogger-avatar">${data.username.charAt(0).toUpperCase()}</div>
                    <div>
                        <h3>${data.name} (@${data.username})</h3>
                        <p>${data.description || '暂无描述'}</p>
                    </div>
                </div>
                <div class="blogger-stats">
                    <div class="stat-item">
                        <div class="stat-value">${formatNumber(data.followers_count)}</div>
                        <div class="stat-label">粉丝</div>
                    </div>
                    <div class="stat-item">
                        <div class="stat-value">${formatNumber(data.tweet_count)}</div>
                        <div class="stat-label">推文</div>
                    </div>
                </div>
            </div>
        `;
        
        document.getElementById('blogger-info').innerHTML = html;
    } catch (error) {
        document.getElementById('blogger-info').innerHTML = '<p style="color: #dc3545;">加载失败: ' + error + '</p>';
    }
}

// 加载调度器状态
async function loadSchedulerStatus() {
    try {
        const response = await fetch('/api/scheduler/status');
        if (!response.ok) throw new Error('获取调度器状态失败');
        
        const data = await response.json();
        
        isSchedulerRunning = data.running;
        currentBlogger = data.current_blogger;
        currentInterval = data.interval;
        
        // 更新按钮状态
        const startBtn = document.getElementById('start-btn');
        const stopBtn = document.getElementById('stop-btn');
        startBtn.disabled = isSchedulerRunning;
        stopBtn.disabled = !isSchedulerRunning;
        
        const statusClass = isSchedulerRunning ? 'status-running' : 'status-stopped';
        const statusDot = isSchedulerRunning ? 'status-dot-running' : 'status-dot-stopped';
        const statusText = isSchedulerRunning ? '运行中' : '已停止';
        
        const html = `
            <div class="status-indicator ${statusClass}">
                <div class="status-dot ${statusDot}"></div>
                <span>${statusText}</span>
            </div>
            <p>监控博主: ${currentBlogger}</p>
            <p>任务间隔: ${currentInterval}秒</p>
            <p>上次执行: ${data.last_execution ? formatTime(data.last_execution) : '从未执行'}</p>
            <p>执行次数: ${data.execution_count || 0}</p>
        `;
        
        document.getElementById('scheduler-status').innerHTML = html;
    } catch (error) {
        document.getElementById('scheduler-status').innerHTML = '<p style="color: #dc3545;">加载失败: ' + error + '</p>';
    }
}

// 加载推文列表
async function loadTweets() {
    try {
        const response = await fetch('/api/tweets?limit=10');
        if (!response.ok) throw new Error('获取推文列表失败');
        
        const tweets = await response.json();
        
        if (tweets.length === 0) {
            document.getElementById('tweets-list').innerHTML = '<p>暂无推文</p>';
            return;
        }
        
        let html = '<div class="tweet-list">';
        tweets.forEach(tweet => {
            const statusClass = getStatusClass(tweet.status);
            const statusText = getStatusText(tweet.status);
            const timeAgo = tweet.created_at ? formatTimeAgo(tweet.created_at) : '';
            
            html += `
                <div class="tweet-item">
                    <div class="tweet-content">
                        <div class="tweet-original"><strong>原文:</strong> ${escapeHtml(tweet.original_text || '')}</div>
                        <div class="tweet-translated"><strong>翻译:</strong> ${escapeHtml(tweet.translated_text || '')}</div>
                    </div>
                    <div class="tweet-meta">
                        <span>ID: ${tweet.tweet_id}</span>
                        <span class="${statusClass}">${statusText}</span>
                    </div>
                    <div class="tweet-actions">
                        ${tweet.status === 'pending' ? 
                            `<button class="btn-small btn-primary" onclick="publishTweet('${tweet.tweet_id}')">发布</button>` : ''}
                        ${tweet.status === 'published' ? 
                            `<button class="btn-small btn-warning" onclick="deleteTweet('${tweet.tweet_id}')">删除</button>` : ''}
                        ${tweet.status === 'deleted' ? 
                            `<button class="btn-small btn-primary" onclick="restoreTweet('${tweet.tweet_id}')">恢复</button>` : ''}
                    </div>
                    ${timeAgo ? `<div style="font-size: 0.8em; color: #999; margin-top: 5px;">${timeAgo}</div>` : ''}
                </div>
            `;
        });
        html += '</div>';
        
        document.getElementById('tweets-list').innerHTML = html;
    } catch (error) {
        document.getElementById('tweets-list').innerHTML = '<p style="color: #dc3545;">加载失败: ' + error + '</p>';
    }
}

// 加载统计信息
async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        if (!response.ok) throw new Error('获取统计信息失败');
        
        const stats = await response.json();
        
        const html = `
            <div class="stats-panel">
                <div class="stat-card">
                    <div class="stat-card-value">${stats.total || 0}</div>
                    <div class="stat-card-label">总推文</div>
                </div>
                <div class="stat-card">
                    <div class="stat-card-value">${stats.pending || 0}</div>
                    <div class="stat-card-label">待发布</div>
                </div>
                <div class="stat-card">
                    <div class="stat-card-value">${stats.published || 0}</div>
                    <div class="stat-card-label">已发布</div>
                </div>
                <div class="stat-card">
                    <div class="stat-card-value">${stats.deleted || 0}</div>
                    <div class="stat-card-label">已删除</div>
                </div>
            </div>
        `;
        
        document.getElementById('stats-panel').innerHTML = html;
    } catch (error) {
        document.getElementById('stats-panel').innerHTML = '<p style="color: #dc3545;">加载失败: ' + error + '</p>';
    }
}

// 控制函数
async function startScheduler() {
    try {
        const response = await fetch('/api/scheduler/start', { method: 'POST' });
        const result = await response.json();
        showNotification(result.message, result.success ? 'success' : 'error');
        await loadSchedulerStatus();
    } catch (error) {
        showNotification('启动失败: ' + error, 'error');
    }
}

async function stopScheduler() {
    try {
        const response = await fetch('/api/scheduler/stop', { method: 'POST' });
        const result = await response.json();
        showNotification(result.message, result.success ? 'success' : 'error');
        await loadSchedulerStatus();
    } catch (error) {
        showNotification('停止失败: ' + error, 'error');
    }
}

async function executeNow() {
    try {
        const response = await fetch('/api/scheduler/execute', { method: 'POST' });
        const result = await response.json();
        showNotification(result.message, result.success ? 'success' : 'error');
        await loadSchedulerStatus();
    } catch (error) {
        showNotification('执行失败: ' + error, 'error');
    }
}

async function updateBlogger() {
    const bloggerInput = document.getElementById('blogger-input');
    const blogger = bloggerInput.value.trim();
    
    if (!blogger) {
        showNotification('请输入博主用户名', 'error');
        return;
    }
    
    try {
        const response = await fetch('/api/scheduler/blogger', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ blogger })
        });
        const result = await response.json();
        showNotification(result.message, result.success ? 'success' : 'error');
        await loadBloggerInfo();
        await loadSchedulerStatus();
    } catch (error) {
        showNotification('更新失败: ' + error, 'error');
    }
}

async function updateInterval() {
    const intervalInput = document.getElementById('interval-input');
    const interval = parseInt(intervalInput.value);
    
    if (isNaN(interval) || interval < 10) {
        showNotification('间隔时间不能小于10秒', 'error');
        return;
    }
    
    try {
        const response = await fetch('/api/scheduler/interval', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ interval })
        });
        const result = await response.json();
        showNotification(result.message, result.success ? 'success' : 'error');
        await loadSchedulerStatus();
    } catch (error) {
        showNotification('更新失败: ' + error, 'error');
    }
}

async function publishTweet(tweetId) {
    try {
        const response = await fetch(`/api/tweet/${tweetId}/publish`, { method: 'POST' });
        const result = await response.json();
        showNotification(result.message, result.success ? 'success' : 'error');
        await loadTweets();
        await loadStats();
    } catch (error) {
        showNotification('发布失败: ' + error, 'error');
    }
}

async function deleteTweet(tweetId) {
    if (!confirm('确定要删除这条推文吗？')) return;
    
    try {
        const response = await fetch(`/api/tweet/${tweetId}/delete`, { method: 'POST' });
        const result = await response.json();
        showNotification(result.message, result.success ? 'success' : 'error');
        await loadTweets();
        await loadStats();
    } catch (error) {
        showNotification('删除失败: ' + error, 'error');
    }
}

async function restoreTweet(tweetId) {
    try {
        const response = await fetch(`/api/tweet/${tweetId}/restore`, { method: 'POST' });
        const result = await response.json();
        showNotification(result.message, result.success ? 'success' : 'error');
        await loadTweets();
        await loadStats();
    } catch (error) {
        showNotification('恢复失败: ' + error, 'error');
    }
}

// 工具函数
function formatNumber(num) {
    if (num >= 1000000) {
        return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'K';
    }
    return num.toString();
}

function formatTime(isoString) {
    const date = new Date(isoString);
    return date.toLocaleString('zh-CN');
}

function formatTimeAgo(isoString) {
    const date = new Date(isoString);
    const now = new Date();
    const diffMs = now - date;
    const diffSec = Math.floor(diffMs / 1000);
    const diffMin = Math.floor(diffSec / 60);
    const diffHour = Math.floor(diffMin / 60);
    const diffDay = Math.floor(diffHour / 24);
    
    if (diffDay > 0) return `${diffDay}天前`;
    if (diffHour > 0) return `${diffHour}小时前`;
    if (diffMin > 0) return `${diffMin}分钟前`;
    return `${diffSec}秒前`;
}

function getStatusClass(status) {
    switch (status) {
        case 'pending': return 'status-pending';
        case 'published': return 'status-published';
        case 'deleted': return 'status-deleted';
        default: return '';
    }
}

function getStatusText(status) {
    switch (status) {
        case 'pending': return '待发布';
        case 'published': return '已发布';
        case 'deleted': return '已删除';
        default: return status;
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showNotification(message, type = 'info') {
    // 移除之前的通知
    const oldNotification = document.querySelector('.notification');
    if (oldNotification) oldNotification.remove();
    
    // 创建新通知
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;
    notification.style.position = 'fixed';
    notification.style.top = '20px';
    notification.style.right = '20px';
    notification.style.padding = '12px 20px';
    notification.style.borderRadius = '6px';
    notification.style.color = 'white';
    notification.style.fontWeight = '600';
    notification.style.boxShadow = '0 5px 15px rgba(0,0,0,0.2)';
    notification.style.zIndex = '1000';
    notification.style.animation = 'slideIn 0.3s ease-out';
    
    document.body.appendChild(notification);
    
    // 3秒后自动移除
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// 添加动画样式
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    @keyframes slideOut {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
    .status-pending {
        background: #fff3cd;
        color: #856404;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.8em;
    }
    .status-published {
        background: #d4edda;
        color: #155724;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.8em;
    }
    .status-deleted {
        background: #f8d7da;
        color: #721c24;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.8em;
    }
`;
document.head.appendChild(style);