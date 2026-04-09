#!/bin/bash
# X推文翻译系统 - 启动停止管理脚本
# 使用方法: ./x-tweet-manager.sh [start|stop|restart|status|logs|help]

set -e

# 配置
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_NAME="X推文翻译系统"
PID_FILE="$PROJECT_DIR/.x-tweet.pid"
LOG_FILE="$PROJECT_DIR/logs/app.log"
PYTHON_CMD="python3"
MAIN_SCRIPT="$PROJECT_DIR/run_system.py"
PORT=8888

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
    
    # 检查依赖
    if [ ! -f "$PROJECT_DIR/requirements.txt" ]; then
        log_warning "未找到requirements.txt文件"
    fi
}

# 检查端口占用
check_port() {
    if command -v lsof &> /dev/null; then
        if lsof -i :$PORT &> /dev/null; then
            log_warning "端口 $PORT 已被占用"
            return 1
        fi
    elif command -v netstat &> /dev/null; then
        if netstat -tuln | grep ":$PORT " &> /dev/null; then
            log_warning "端口 $PORT 已被占用"
            return 1
        fi
    fi
    return 0
}

# 启动系统
start_system() {
    log_info "正在启动 $APP_NAME..."
    
    # 检查是否已在运行
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p $PID > /dev/null 2>&1; then
            log_warning "$APP_NAME 已在运行 (PID: $PID)"
            return 0
        else
            log_warning "发现旧的PID文件，正在清理..."
            rm -f "$PID_FILE"
        fi
    fi
    
    # 检查端口
    if ! check_port; then
        log_error "端口 $PORT 被占用，无法启动"
        return 1
    fi
    
    # 检查Python环境
    check_python
    
    # 创建必要的目录
    mkdir -p "$PROJECT_DIR/logs"
    mkdir -p "$PROJECT_DIR/data"
    mkdir -p "$PROJECT_DIR/data/backups"
    
    # 启动系统
    log_info "启动命令: $PYTHON_CMD $MAIN_SCRIPT"
    
    # 后台启动并保存PID
    nohup $PYTHON_CMD $MAIN_SCRIPT > "$LOG_FILE" 2>&1 &
    PID=$!
    
    # 保存PID
    echo $PID > "$PID_FILE"
    
    # 等待系统启动
    log_info "等待系统启动..."
    sleep 3
    
    # 检查是否启动成功
    if ps -p $PID > /dev/null 2>&1; then
        log_success "$APP_NAME 启动成功！"
        log_success "PID: $PID"
        log_success "日志文件: $LOG_FILE"
        log_success "Web界面: http://localhost:$PORT"
        
        # 显示启动日志
        if [ -f "$LOG_FILE" ]; then
            log_info "最近日志:"
            tail -5 "$LOG_FILE"
        fi
    else
        log_error "$APP_NAME 启动失败"
        rm -f "$PID_FILE"
        return 1
    fi
}

# 停止系统
stop_system() {
    log_info "正在停止 $APP_NAME..."
    
    if [ ! -f "$PID_FILE" ]; then
        log_warning "未找到PID文件，系统可能未运行"
        return 0
    fi
    
    PID=$(cat "$PID_FILE")
    
    if ps -p $PID > /dev/null 2>&1; then
        log_info "停止进程 (PID: $PID)..."
        kill $PID
        
        # 等待进程停止
        for i in {1..10}; do
            if ! ps -p $PID > /dev/null 2>&1; then
                break
            fi
            sleep 1
        done
        
        if ps -p $PID > /dev/null 2>&1; then
            log_warning "进程未正常停止，强制终止..."
            kill -9 $PID
            sleep 1
        fi
        
        rm -f "$PID_FILE"
        log_success "$APP_NAME 已停止"
    else
        log_warning "进程不存在 (PID: $PID)，清理PID文件"
        rm -f "$PID_FILE"
    fi
}

# 重启系统
restart_system() {
    stop_system
    sleep 2
    start_system
}

# 查看状态
status_system() {
    log_info "$APP_NAME 状态检查"
    echo "项目目录: $PROJECT_DIR"
    echo "Web端口: $PORT"
    echo "日志文件: $LOG_FILE"
    echo ""
    
    # 检查进程
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p $PID > /dev/null 2>&1; then
            log_success "✅ 运行中 (PID: $PID)"
            
            # 检查端口
            if check_port; then
                log_success "✅ 端口 $PORT 可用"
            else
                log_warning "⚠️  端口 $PORT 被占用"
            fi
            
            # 显示进程信息
            echo ""
            log_info "进程信息:"
            ps -p $PID -o pid,user,%cpu,%mem,etime,cmd
            
            # 显示最近日志
            if [ -f "$LOG_FILE" ]; then
                echo ""
                log_info "最近日志 (最后5行):"
                tail -5 "$LOG_FILE"
            fi
        else
            log_error "❌ PID文件存在但进程未运行"
            log_warning "建议: 运行 './x-tweet-manager.sh restart' 清理并重启"
        fi
    else
        log_warning "⚠️  未运行"
    fi
    
    # 检查端口占用情况
    echo ""
    log_info "端口 $PORT 占用情况:"
    if command -v lsof &> /dev/null; then
        lsof -i :$PORT 2>/dev/null || echo "端口未占用"
    elif command -v netstat &> /dev/null; then
        netstat -tuln | grep ":$PORT " 2>/dev/null || echo "端口未占用"
    else
        echo "无法检查端口占用情况"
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

# 显示帮助
show_help() {
    echo -e "${BLUE}$APP_NAME 管理脚本${NC}"
    echo ""
    echo "使用方法: $0 [命令]"
    echo ""
    echo "命令:"
    echo "  start       启动系统"
    echo "  stop        停止系统"
    echo "  restart     重启系统"
    echo "  status      查看系统状态"
    echo "  logs        查看日志 (默认显示最近20行)"
    echo "  logs tail   实时查看日志"
    echo "  logs error  查看错误日志"
    echo "  logs full   查看完整日志"
    echo "  help        显示此帮助信息"
    echo ""
    echo "示例:"
    echo "  $0 start     # 启动系统"
    echo "  $0 status    # 查看状态"
    echo "  $0 logs tail # 实时查看日志"
    echo ""
    echo "Web界面: http://localhost:$PORT"
    echo "项目目录: $PROJECT_DIR"
}

# 主函数
main() {
    case "$1" in
        "start")
            start_system
            ;;
        "stop")
            stop_system
            ;;
        "restart")
            restart_system
            ;;
        "status")
            status_system
            ;;
        "logs")
            show_logs "$2"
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