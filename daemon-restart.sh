#!/bin/bash
# X推文翻译系统 - macOS守护进程重启脚本

# 获取脚本所在目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 使用守护进程脚本
"$SCRIPT_DIR/x-tweet-daemon.sh" restart