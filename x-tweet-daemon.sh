#!/bin/bash
# X推文翻译系统 - macOS守护进程脚本
# 确保在锁屏后保持运行

set -e

# 配置
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_NAME="X推文翻译系统"
PID_FILE="$PROJECT_DIR/.x-tweet.pid"
LOG_FILE="$PROJECT_DIR/logs/app.log"
PYTHON_CMD="python3"
MAIN_SCRIPT="$PROJECT_DIR/run_system.py"
PORT=8888
LAUNCH_AGENT_NAME="com.user.x-tweet-translator"
LAUNCH_AGENT_FILE="$HOME/Library/LaunchAgents/$LAUNCH_AGENT_NAME.plist"

# 颜色定义
if [ -t 1 ]; then
    RED='\033[0;31m'
    GREEN='\033[0;32m'
    YELLOW='\033[1;33m'
    BLUE='\033[0;34m'
    NC='\033[0m' # No Color
else
    RED=''
    GREEN=''
    YELLOW=''
    BLUE=''
    NC=''
fi

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查macOS
check_macos() {
    if [[ "$(uname)" != "Darwin" ]]; then
        log_error "此脚本仅适用于macOS系统"
        exit 1
    fi
}

# 检查Python环境
check_python() {
    if ! command -v $PYTHON_CMD &> /dev/null; then
        log_error "Python3未安装，请先安装Python3"
        exit 1
    fi
    
    # 检查虚拟环境
    if [ -d "$PROJECT_DIR/venv" ]; then
        if [ -f "$PROJECT_DIR/venv/bin/activate" ]; then
            log_info "检测到虚拟环境，正在激活..."
            source "$PROJECT_DIR/venv/bin/activate"
        fi
    fi
}

# 创建LaunchAgent plist文件
create_launch_agent() {
    log_info "创建LaunchAgent配置文件..."
    
    # 确保LaunchAgents目录存在
    mkdir -p "$HOME/Library/LaunchAgents"
    
    # 创建plist文件
    cat > "$LAUNCH_AGENT_FILE" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>$LAUNCH_AGENT_NAME</string>
    
    <key>ProgramArguments</key>
    <array>
        <string>$PYTHON_CMD</string>
        <string>$MAIN_SCRIPT</string>
    </array>
    
    <key>WorkingDirectory</key>
    <string>$PROJECT_DIR</string>
    
    <key>StandardOutPath</key>
    <string>$LOG_FILE</string>
    
    <key>StandardErrorPath</key>
    <string>$LOG_FILE</string>
    
    <key>RunAtLoad</key>
    <true/>
    
    <key>KeepAlive</key>
    <dict>
        <key>SuccessfulExit</key>
        <false/>
    </dict>
    
    <key>ProcessType</key>
    <string>Background</string>
    
    <key>Nice</key>
    <integer>1</integer>
    
    <key>LowPriorityIO</key>
    <true/>
    
    <key>LowPriorityBackgroundIO</key>
    <true/>
    
    <key>AbandonProcessGroup</key>
    <true/>
    
    <key>EnableGlobbing</key>
    <false/>
    
    <key>EnableTransactions</key>
    <false/>
    
    <key>LaunchOnlyOnce</key>
    <true/>
    
    <key>SessionCreate</key>
    <true/>
</dict>
</plist>
EOF
    
    if [ $? -eq 0 ]; then
        log_success "LaunchAgent配置文件创建成功: $LAUNCH_AGENT_FILE"
        
        # 设置正确的权限
        chmod 644 "$LAUNCH_AGENT_FILE"
        log_info "文件权限已设置"
    else
        log_error "创建LaunchAgent配置文件失败"
        return 1
    fi
}

# 启动为守护进程（使用LaunchAgent）
start_daemon() {
    log_info "启动 $APP_NAME 为守护进程..."
    
    # 检查是否已在运行
    if launchctl list | grep -q "$LAUNCH_AGENT_NAME"; then
        log_warning "$APP_NAME 已在运行 (LaunchAgent)"
        return 0
    fi
    
    # 检查Python环境
    check_python
    
    # 创建必要的目录
    mkdir -p "$PROJECT_DIR/logs"
    mkdir -p "$PROJECT_DIR/data"
    mkdir -p "$PROJECT_DIR/data/backups"
    
    # 创建LaunchAgent配置文件
    create_launch_agent
    
    # 加载并启动LaunchAgent
    log_info "加载LaunchAgent..."
    launchctl load "$LAUNCH_AGENT_FILE"
    
    if [ $? -eq 0 ]; then
        log_success "LaunchAgent加载成功"
        
        # 等待启动
        log_info "等待进程启动..."
        sleep 3
        
        # 检查是否启动成功
        if launchctl list | grep -q "$LAUNCH_AGENT_NAME"; then
            log_success "$APP_NAME 已作为守护进程启动！"
            log_success "LaunchAgent名称: $LAUNCH_AGENT_NAME"
            log_success "日志文件: $LOG_FILE"
            log_success "Web界面: http://localhost:$PORT"
            
            # 显示启动日志
            if [ -f "$LOG_FILE" ]; then
                log_info "最近日志:"
                tail -5 "$LOG_FILE"
            fi
            
            # 显示LaunchAgent状态
            log_info "LaunchAgent状态:"
            launchctl list | grep "$LAUNCH_AGENT_NAME"
        else
            log_error "LaunchAgent启动失败"
            return 1
        fi
    else
        log_error "加载LaunchAgent失败"
        return 1
    fi
}

# 停止守护进程
stop_daemon() {
    log_info "停止 $APP_NAME 守护进程..."
    
    # 检查是否在运行
    if launchctl list | grep -q "$LAUNCH_AGENT_NAME"; then
        log_info "停止LaunchAgent..."
        launchctl unload "$LAUNCH_AGENT_FILE"
        
        # 等待停止
        sleep 2
        
        if ! launchctl list | grep -q "$LAUNCH_AGENT_NAME"; then
            log_success "$APP_NAME 守护进程已停止"
            
            # 可选：删除plist文件
            # rm -f "$LAUNCH_AGENT_FILE"
            # log_info "LaunchAgent配置文件已删除"
        else
            log_warning "LaunchAgent可能未完全停止，尝试强制停止..."
            launchctl remove "$LAUNCH_AGENT_NAME"
            sleep 1
        fi
    else
        log_warning "$APP_NAME 未作为守护进程运行"
    fi
    
    # 清理旧的PID文件（如果存在）
    if [ -f "$PID_FILE" ]; then
        rm -f "$PID_FILE"
        log_info "清理旧的PID文件"
    fi
}

# 重启守护进程
restart_daemon() {
    stop_daemon
    sleep 2
    start_daemon
}

# 查看守护进程状态
status_daemon() {
    log_info "$APP_NAME 守护进程状态检查"
    echo "项目目录: $PROJECT_DIR"
    echo "Web端口: $PORT"
    echo "日志文件: $LOG_FILE"
    echo "LaunchAgent: $LAUNCH_AGENT_NAME"
    echo ""
    
    # 检查LaunchAgent状态
    if launchctl list | grep -q "$LAUNCH_AGENT_NAME"; then
        log_success "✅ 作为守护进程运行中"
        
        # 显示详细状态
        log_info "LaunchAgent详细信息:"
        launchctl list "$LAUNCH_AGENT_NAME"
        
        # 检查端口
        log_info "端口 $PORT 占用情况:"
        if lsof -i :$PORT > /dev/null 2>&1; then
            log_success "✅ 端口 $PORT 正在监听"
            lsof -i :$PORT | head -5
        else
            log_warning "⚠️  端口 $PORT 未监听"
        fi
        
        # 显示最近日志
        if [ -f "$LOG_FILE" ]; then
            echo ""
            log_info "最近日志 (最后10行):"
            tail -10 "$LOG_FILE"
        fi
    else
        log_warning "⚠️  未作为守护进程运行"
        
        # 检查是否有普通进程在运行
        if lsof -i :$PORT > /dev/null 2>&1; then
            log_info "检测到普通进程在运行:"
            lsof -i :$PORT
            echo ""
            log_warning "建议: 使用守护进程模式以确保锁屏后继续运行"
        fi
    fi
}

# 查看日志
show_logs() {
    if [ ! -f "$LOG_FILE" ]; then
        log_error "日志文件不存在: $LOG_FILE"
        return 1
    fi
    
    case "$1" in
        "tail")
            log_info "实时日志 (Ctrl+C 退出):"
            tail -f "$LOG_FILE"
            ;;
        "error")
            log_info "错误日志:"
            grep -E "(ERROR|FAILED|WARNING)" "$LOG_FILE" | tail -20
            ;;
        "full")
            log_info "完整日志:"
            cat "$LOG_FILE"
            ;;
        *)
            log_info "最近日志 (最后20行):"
            tail -20 "$LOG_FILE"
            ;;
    esac
}

# 清理所有
cleanup() {
    log_info "清理 $APP_NAME..."
    
    # 停止守护进程
    stop_daemon
    
    # 删除LaunchAgent文件
    if [ -f "$LAUNCH_AGENT_FILE" ]; then
        rm -f "$LAUNCH_AGENT_FILE"
        log_success "LaunchAgent配置文件已删除"
    fi
    
    # 清理PID文件
    if [ -f "$PID_FILE" ]; then
        rm -f "$PID_FILE"
        log_info "PID文件已清理"
    fi
    
    log_success "清理完成"
}

# 显示帮助
show_help() {
    echo -e "${BLUE}$APP_NAME - macOS守护进程管理脚本${NC}"
    echo ""
    echo "此脚本确保系统在macOS锁屏后保持运行"
    echo ""
    echo "使用方法: $0 [命令]"
    echo ""
    echo "命令:"
    echo "  start       启动为守护进程（锁屏后保持运行）"
    echo "  stop        停止守护进程"
    echo "  restart     重启守护进程"
    echo "  status      查看守护进程状态"
    echo "  logs        查看日志"
    echo "  cleanup     完全清理（停止并删除配置文件）"
    echo "  help        显示此帮助信息"
    echo ""
    echo "示例:"
    echo "  $0 start     # 启动为守护进程"
    echo "  $0 status    # 查看状态"
    echo "  $0 logs tail # 实时查看日志"
    echo "  $0 cleanup   # 完全清理"
    echo ""
    echo "注意:"
    echo "  - 使用LaunchAgent确保锁屏后继续运行"
    echo "  - 启动后会在登录时自动运行"
    echo "  - 日志文件: $LOG_FILE"
    echo "  - Web界面: http://localhost:$PORT"
    echo ""
    echo "与普通脚本的区别:"
    echo "  - ✅ 锁屏后继续运行"
    echo "  - ✅ 登录时自动启动"
    echo "  - ✅ 系统重启后自动恢复"
    echo "  - ✅ 更好的进程管理"
}

# 主函数
main() {
    # 检查macOS
    check_macos
    
    case "$1" in
        "start")
            start_daemon
            ;;
        "stop")
            stop_daemon
            ;;
        "restart")
            restart_daemon
            ;;
        "status")
            status_daemon
            ;;
        "logs")
            show_logs "$2"
            ;;
        "cleanup")
            cleanup
            ;;
        "help"|"-h"|"--help")
            show_help
            ;;
        *)
            if [ -z "$1" ]; then
                show_help
            else
                log_error "未知命令: $1"
                echo ""
                show_help
                exit 1
            fi
            ;;
    esac
}

# 运行主函数
main "$@"