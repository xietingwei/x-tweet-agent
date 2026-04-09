# 🐦 X推文翻译系统

一个自动监控、翻译和发布X（Twitter）推文的Python系统，具有Web控制界面。

## 🚀 核心功能

- 🔍 **智能监控** - 自动监控指定X博主的最新原创推文（排除转发/回复）
- 🌐 **本地化改写** - 使用DeepSeek API进行专业本地化改写，避免平台限流
- 🚀 **自动发布** - 翻译后自动发布到X平台（可配置开关）
- ⏰ **定时任务** - 每60秒自动检查新推文（可配置间隔）
- 💾 **数据存储** - SQLite数据库存储所有数据
- 🖥️ **Web控制** - 浏览器界面实时控制系统（端口8888）

## 📦 快速开始

### 1. 安装依赖
```bash
# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置系统
复制配置文件模板并填入你的API密钥：
```bash
cp config.example.yaml config.yaml
# 编辑config.yaml，填入X API和DeepSeek API密钥
```

### 3. 启动系统
```bash
python3 run_system.py
```

### 4. 访问界面
打开浏览器访问：http://localhost:8888

## 🔧 高级功能

### 🛡️ 抗限流设计
- **本地化改写**而非简单翻译，避免机器翻译特征
- **专业风格**模仿真实金融科技从业者的专业分享
- **智能过滤**只获取原创推文，排除转发、回复和补充说明

### 📊 Web控制面板
- 实时启动/停止监控任务
- 查看博主信息和系统状态
- 管理推文（发布/删除）
- 动态更新界面

### 🐧 macOS守护进程
```bash
# 启动为守护进程（锁屏后保持运行）
./x-tweet-daemon.sh start

# 查看状态
./x-tweet-daemon.sh status

# 停止
./x-tweet-daemon.sh stop
```

## 📁 项目结构

```
x-tweet-agent/
├── README.md                    # 项目说明（本文档）
├── README_FINAL.md              # 详细功能说明
├── config.example.yaml          # 配置文件模板
├── run_system.py               # 系统启动入口
├── src/                        # 源代码
│   ├── config.py              # 配置管理
│   ├── x_client.py            # X API客户端（含智能过滤）
│   ├── translator.py          # 本地化改写器
│   ├── scheduler.py           # 任务调度器
│   ├── web_server.py          # Web服务器
│   └── ...                    # 其他模块
├── scripts/                    # 启动脚本
└── requirements.txt           # Python依赖
```

## ⚙️ 配置说明

关键配置项（在`config.yaml`中）：
- `api.x.*` - X API密钥（需要从X开发者平台获取）
- `api.deepseek.api_key` - DeepSeek API密钥
- `blogger.default` - 监控的博主用户名
- `scheduler.enabled` - 是否自动启动任务（默认true）
- `handlers.publish.auto_publish` - 是否自动发布（默认true）

## 📝 注意事项

1. **API密钥安全** - 保护`config.yaml`文件，不要提交到版本控制
2. **平台限制** - 遵守X API和DeepSeek API的使用限制
3. **网络环境** - 中国用户可能需要配置代理（在`config.yaml`中启用）
4. **内容合规** - 请确保发布内容符合平台规则

## 📄 许可证

本项目仅供学习和研究使用，请遵守相关平台的使用条款。

---

详细文档请查看 [README_FINAL.md](README_FINAL.md) 和 [SCRIPT_USAGE.md](SCRIPT_USAGE.md)。