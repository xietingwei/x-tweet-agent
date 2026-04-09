# X推文翻译系统 - 脚本使用说明

## 📋 脚本概览

系统提供了多个脚本用于管理和监控：

### 主要脚本
1. **`x-tweet-manager.sh`** - 完整的管理脚本（功能最全）
2. **`start.sh`** - 简化启动脚本
3. **`stop.sh`** - 简化停止脚本  
4. **`restart.sh`** - 简化重启脚本
5. **`status.sh`** - 简化状态查看脚本
6. **`run_system.py`** - Python直接启动脚本

### 辅助脚本
- `scripts/start.sh` - 旧的启动脚本（兼容性保留）
- `scripts/stop.sh` - 旧的停止脚本（兼容性保留）

## 🚀 快速开始

### 方法1：使用简化脚本（推荐）
```bash
# 启动系统
./start.sh

# 停止系统
./stop.sh

# 重启系统
./restart.sh

# 查看状态
./status.sh
```

### 方法2：使用完整管理脚本
```bash
# 查看所有命令
./x-tweet-manager.sh help

# 启动系统
./x-tweet-manager.sh start

# 停止系统
./x-tweet-manager.sh stop

# 重启系统
./x-tweet-manager.sh restart

# 查看状态
./x-tweet-manager.sh status

# 查看日志
./x-tweet-manager.sh logs        # 最近20行
./x-tweet-manager.sh logs tail   # 实时日志
./x-tweet-manager.sh logs error  # 错误日志
./x-tweet-manager.sh logs full   # 完整日志
```

### 方法3：直接使用Python
```bash
python3 run_system.py
```

## 📊 脚本功能详解

### 1. `x-tweet-manager.sh` - 完整管理脚本

#### 功能特性：
- ✅ **自动检测虚拟环境** - 如果存在venv目录则自动激活
- ✅ **进程管理** - 保存PID文件，防止重复启动
- ✅ **端口检查** - 检查8888端口是否被占用
- ✅ **目录创建** - 自动创建logs、data等必要目录
- ✅ **彩色输出** - 不同级别的信息使用不同颜色
- ✅ **详细日志** - 显示启动状态和最近日志

#### 命令说明：
```bash
# 启动系统
./x-tweet-manager.sh start
# 输出: [INFO] 正在启动 X推文翻译系统...
#       [SUCCESS] X推文翻译系统 启动成功！
#       [SUCCESS] PID: 12345
#       [SUCCESS] Web界面: http://localhost:8888

# 停止系统
./x-tweet-manager.sh stop
# 输出: [INFO] 正在停止 X推文翻译系统...
#       [SUCCESS] X推文翻译系统 已停止

# 重启系统
./x-tweet-manager.sh restart
# 输出: [INFO] 正在停止 X推文翻译系统...
#       [SUCCESS] X推文翻译系统 已停止
#       [INFO] 正在启动 X推文翻译系统...
#       [SUCCESS] X推文翻译系统 启动成功！

# 查看状态
./x-tweet-manager.sh status
# 输出: [INFO] X推文翻译系统 状态检查
#       项目目录: /path/to/x-tweet-translator
#       Web端口: 8888
#       [SUCCESS] ✅ 运行中 (PID: 12345)
#       [SUCCESS] ✅ 端口 8888 可用
#       进程信息: PID USER %CPU %MEM ELAPSED CMD
#       [INFO] 最近日志 (最后5行): ...

# 查看日志
./x-tweet-manager.sh logs        # 最近20行日志
./x-tweet-manager.sh logs tail   # 实时跟踪日志
./x-tweet-manager.sh logs error  # 只显示错误和警告
./x-tweet-manager.sh logs full   # 显示完整日志文件

# 显示帮助
./x-tweet-manager.sh help
```

### 2. 简化脚本系列

#### `start.sh` - 启动脚本
```bash
./start.sh
```
等同于：`./x-tweet-manager.sh start`

#### `stop.sh` - 停止脚本
```bash
./stop.sh
```
等同于：`./x-tweet-manager.sh stop`

#### `restart.sh` - 重启脚本
```bash
./restart.sh
```
等同于：`./x-tweet-manager.sh restart`

#### `status.sh` - 状态脚本
```bash
./status.sh
```
等同于：`./x-tweet-manager.sh status`

## 🔧 脚本工作原理

### 启动过程：
1. **检查环境** - 检查Python3、虚拟环境
2. **检查端口** - 检查8888端口是否可用
3. **创建目录** - 创建logs、data等必要目录
4. **启动进程** - 后台运行Python程序
5. **保存PID** - 保存进程ID到 `.x-tweet.pid`
6. **验证启动** - 检查进程是否正常运行
7. **显示信息** - 显示PID、日志位置、Web地址

### 停止过程：
1. **读取PID** - 从 `.x-tweet.pid` 读取进程ID
2. **发送信号** - 发送终止信号给进程
3. **等待停止** - 等待进程正常停止
4. **强制终止** - 如果未停止则强制终止
5. **清理文件** - 删除PID文件

### 状态检查：
1. **进程检查** - 检查进程是否运行
2. **端口检查** - 检查8888端口状态
3. **日志显示** - 显示最近日志
4. **信息汇总** - 显示所有相关信息

## 📁 文件说明

### 生成的文件：
- **`.x-tweet.pid`** - 进程ID文件（启动时创建，停止时删除）
- **`logs/app.log`** - 系统日志文件
- **`data/tweets.db`** - SQLite数据库文件
- **`data/backups/`** - 数据库备份目录

### 脚本文件：
- **`x-tweet-manager.sh`** - 主管理脚本（6923字节）
- **`start.sh`** - 启动脚本（153字节）
- **`stop.sh`** - 停止脚本（152字节）
- **`restart.sh`** - 重启脚本（155字节）
- **`status.sh`** - 状态脚本（156字节）
- **`run_system.py`** - Python启动脚本（127字节）

## 🎯 使用场景

### 场景1：首次启动
```bash
# 1. 进入项目目录
cd x-tweet-translator

# 2. 启动系统
./start.sh

# 3. 查看状态
./status.sh

# 4. 访问Web界面
# 打开浏览器访问: http://localhost:8888
```

### 场景2：日常维护
```bash
# 查看系统状态
./status.sh

# 查看最近日志
./x-tweet-manager.sh logs

# 查看错误日志
./x-tweet-manager.sh logs error

# 重启系统（如需要）
./restart.sh
```

### 场景3：问题排查
```bash
# 1. 查看状态
./status.sh

# 2. 查看实时日志
./x-tweet-manager.sh logs tail

# 3. 重启系统
./restart.sh

# 4. 查看启动日志
tail -f logs/app.log
```

### 场景4：定时任务
```bash
# 可以在crontab中设置定时重启
# 每天凌晨3点重启系统
0 3 * * * cd /path/to/x-tweet-translator && ./restart.sh

# 每小时检查状态并发送邮件
0 * * * * cd /path/to/x-tweet-translator && ./status.sh | mail -s "X推文系统状态" admin@example.com
```

## ⚠️ 注意事项

### 1. 权限问题
```bash
# 如果脚本没有执行权限
chmod +x *.sh

# 如果Python脚本没有执行权限
chmod +x run_system.py
```

### 2. 端口冲突
如果8888端口被占用：
```bash
# 查看占用端口的进程
lsof -i :8888
# 或
netstat -tuln | grep :8888

# 修改config.yaml中的端口
# ui:
#   port: 8889  # 改为其他端口
```

### 3. 虚拟环境
如果使用虚拟环境：
```bash
# 手动激活虚拟环境
source venv/bin/activate

# 然后使用脚本
./start.sh
```

### 4. 进程残留
如果异常退出可能导致PID文件残留：
```bash
# 手动清理
rm -f .x-tweet.pid

# 然后重新启动
./start.sh
```

## 🔍 故障排除

### 问题1：脚本无法执行
```bash
# 检查权限
ls -la *.sh

# 添加执行权限
chmod +x *.sh

# 检查脚本格式
head -1 x-tweet-manager.sh
# 应该显示: #!/bin/bash
```

### 问题2：启动失败
```bash
# 查看详细错误
python3 run_system.py

# 检查依赖
pip install -r requirements.txt

# 检查配置文件
cat config.yaml | head -20
```

### 问题3：Web界面无法访问
```bash
# 检查进程状态
./status.sh

# 检查端口
./x-tweet-manager.sh status

# 查看日志
./x-tweet-manager.sh logs error
```

### 问题4：重复启动
```bash
# 检查是否已运行
./status.sh

# 如果已运行，先停止
./stop.sh

# 然后启动
./start.sh
```

## 📈 监控建议

### 1. 基本监控
```bash
# 每天检查状态
./status.sh

# 每周清理旧日志
find logs/ -name "*.log" -mtime +7 -delete
```

### 2. 告警设置
```bash
# 检查系统是否运行
if ! ./status.sh | grep -q "运行中"; then
    echo "系统未运行，需要重启" | mail -s "X推文系统告警" admin@example.com
    ./restart.sh
fi
```

### 3. 性能监控
```bash
# 查看进程资源使用
ps -p $(cat .x-tweet.pid) -o pid,user,%cpu,%mem,etime

# 查看日志大小
du -h logs/app.log

# 查看数据库大小
du -h data/tweets.db
```

## 🎉 脚本优势

### 相比直接运行Python：
1. ✅ **进程管理** - 自动保存PID，方便管理
2. ✅ **错误处理** - 详细的错误提示和恢复
3. ✅ **环境检测** - 自动检测和激活虚拟环境
4. ✅ **端口检查** - 避免端口冲突
5. ✅ **目录创建** - 自动创建必要目录
6. ✅ **彩色输出** - 更友好的用户界面
7. ✅ **日志管理** - 多种日志查看方式
8. ✅ **状态监控** - 完整的系统状态信息

### 相比旧脚本：
1. ✅ **功能更全** - 包含启动、停止、重启、状态、日志
2. ✅ **更稳定** - 更好的错误处理和恢复
3. ✅ **更友好** - 彩色输出和详细提示
4. ✅ **更智能** - 自动检测环境和端口
5. ✅ **更安全** - 防止重复启动和进程残留

---

**使用脚本可以更方便地管理系统，推荐使用 `./start.sh` 和 `./stop.sh` 进行日常操作。**