#!/bin/bash
#
# Deal on Deal 一键部署脚本（方案 A：极致轻量）
# 适用于：Debian/Ubuntu/CentOS 等 Linux 发行版
#
# 用法：
#   chmod +x deploy.sh
#   ./deploy.sh [服务器IP]
#
# 或远程执行：
#   ssh root@your-server-ip "bash -s" < deploy.sh
#

set -e

# 配置
INSTALL_DIR="${INSTALL_DIR:-/opt/deal}"
SERVER_IP="${1:-}"
DARKHTTPD_VERSION="1.14"
DARKHTTPD_URL="https://github.com/emikulic/darkhttpd/releases/download/v${DARKHTTPD_VERSION}/darkhttpd"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查 root 权限
check_root() {
    if [ "$EUID" -ne 0 ]; then
        log_error "请使用 root 权限运行此脚本"
        exit 1
    fi
}

# 安装系统依赖
install_deps() {
    log_info "安装系统依赖..."
    
    if command -v apt-get &> /dev/null; then
        # Debian/Ubuntu
        apt-get update -qq
        apt-get install -y -qq python3 wget curl cron
    elif command -v yum &> /dev/null; then
        # CentOS/RHEL
        yum install -y -q python3 wget curl cronie
    elif command -v apk &> /dev/null; then
        # Alpine
        apk add --no-cache python3 wget curl dcron
    else
        log_warn "未知的包管理器，请手动安装 python3、wget、curl、cron"
    fi
}

# 安装 darkhttpd
install_darkhttpd() {
    if command -v darkhttpd &> /dev/null; then
        log_info "darkhttpd 已安装"
        return
    fi
    
    log_info "安装 darkhttpd..."
    
    # 检测架构
    ARCH=$(uname -m)
    case $ARCH in
        x86_64)
            BINARY_ARCH="amd64"
            ;;
        aarch64|arm64)
            BINARY_ARCH="arm64"
            ;;
        armv7l)
            BINARY_ARCH="arm"
            ;;
        *)
            log_warn "未知架构: $ARCH，尝试从源码编译..."
            install_darkhttpd_from_source
            return
            ;;
    esac
    
    # 下载预编译二进制
    DOWNLOAD_URL="${DARKHTTPD_URL}_${BINARY_ARCH}"
    log_info "下载: $DOWNLOAD_URL"
    
    if wget -q -O /tmp/darkhttpd "$DOWNLOAD_URL"; then
        chmod +x /tmp/darkhttpd
        mv /tmp/darkhttpd /usr/local/bin/darkhttpd
        log_info "darkhttpd 安装成功"
    else
        log_warn "下载预编译版本失败，尝试从源码编译..."
        install_darkhttpd_from_source
    fi
}

# 从源码编译 darkhttpd
install_darkhttpd_from_source() {
    log_info "从源码编译 darkhttpd..."
    
    if ! command -v cc &> /dev/null && ! command -v gcc &> /dev/null; then
        log_info "安装编译工具..."
        if command -v apt-get &> /dev/null; then
            apt-get install -y -qq build-essential
        elif command -v yum &> /dev/null; then
            yum install -y -q gcc make
        fi
    fi
    
    cd /tmp
    wget -q "https://github.com/emikulic/darkhttpd/archive/refs/tags/v${DARKHTTPD_VERSION}.tar.gz"
    tar -xzf "v${DARKHTTPD_VERSION}.tar.gz"
    cd "darkhttpd-${DARKHTTPD_VERSION}"
    make
    cp darkhttpd /usr/local/bin/
    cd -
    rm -rf /tmp/darkhttpd-*
    
    log_info "darkhttpd 编译安装成功"
}

# 部署项目文件
deploy_project() {
    log_info "部署项目文件到 $INSTALL_DIR..."
    
    # 创建目录
    mkdir -p "$INSTALL_DIR"/{frontend,data,logs}
    
    # 如果是本地执行，复制当前目录文件
    if [ -f "./crawler.py" ]; then
        log_info "从本地复制文件..."
        cp index.html app.js style.css "$INSTALL_DIR/" 2>/dev/null || true
        cp crawler.py "$INSTALL_DIR/"
        cp deploy.sh "$INSTALL_DIR/" 2>/dev/null || true
    else
        log_warn "未找到本地项目文件，创建示例文件..."
        create_sample_files
    fi
    
    # 确保文件存在
    [ -f "$INSTALL_DIR/crawler.py" ] || create_sample_files
}

# 创建示例文件（备用）
create_sample_files() {
    log_info "创建示例文件..."
    
    # 创建示例爬虫
    cat > "$INSTALL_DIR/crawler.py" << 'EOF'
#!/usr/bin/env python3
import json
from datetime import datetime
from pathlib import Path

def main():
    data = {
        "version": "1.0",
        "last_updated": datetime.now().isoformat(),
        "metadata": {"total_products": 0, "total_offers": 0},
        "products": [],
        "platforms": [{"id": "moneyhero", "name": "MoneyHero", "color": "#0052ff"}]
    }
    
    output = Path(__file__).parent / "data" / "db.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"Created: {output}")

if __name__ == "__main__":
    main()
EOF
    chmod +x "$INSTALL_DIR/crawler.py"
}

# 初始化数据
init_data() {
    log_info "初始化数据文件..."
    
    python3 "$INSTALL_DIR/crawler.py" || {
        log_warn "爬虫初始化失败，创建空数据库..."
        cat > "$INSTALL_DIR/data/db.json" << 'EOF'
{
  "version": "1.0",
  "last_updated": "2026-01-01T00:00:00Z",
  "metadata": {"total_products": 0, "total_offers": 0},
  "products": [],
  "platforms": [{"id": "moneyhero", "name": "MoneyHero", "color": "#0052ff"}]
}
EOF
    }
}

# 配置定时任务
setup_cron() {
    log_info "配置定时任务..."
    
    # 创建 cron 任务文件
    cat > /etc/cron.d/deal-crawler << EOF
# Deal on Deal 定时爬虫
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin

# 每 6 小时执行一次爬虫
0 */6 * * * root cd $INSTALL_DIR && /usr/bin/python3 crawler.py >> $INSTALL_DIR/logs/crawl.log 2>&1

# 每周清理一次日志（保留 7 天）
0 0 * * 0 root find $INSTALL_DIR/logs -name "*.log" -mtime +7 -delete
EOF
    
    chmod 644 /etc/cron.d/deal-crawler
    
    # 启动 cron 服务
    if command -v systemctl &> /dev/null; then
        systemctl enable cron 2>/dev/null || systemctl enable crond 2>/dev/null || true
        systemctl restart cron 2>/dev/null || systemctl restart crond 2>/dev/null || true
    fi
    
    log_info "定时任务配置完成"
}

# 启动服务
start_services() {
    log_info "启动服务..."
    
    # 停止已有的 darkhttpd
    pkill -f "darkhttpd $INSTALL_DIR" 2>/dev/null || true
    sleep 1
    
    # 启动 darkhttpd
    darkhttpd "$INSTALL_DIR" \
        --port 80 \
        --daemon \
        --log "$INSTALL_DIR/logs/access.log" \
        --no-server-id
    
    # 检查是否启动成功
    sleep 2
    if pgrep -f "darkhttpd $INSTALL_DIR" > /dev/null; then
        log_info "darkhttpd 启动成功"
    else
        log_error "darkhttpd 启动失败"
        return 1
    fi
}

# 配置防火墙
setup_firewall() {
    log_info "配置防火墙..."
    
    if command -v ufw &> /dev/null; then
        ufw allow 80/tcp 2>/dev/null || true
    elif command -v firewall-cmd &> /dev/null; then
        firewall-cmd --permanent --add-port=80/tcp 2>/dev/null || true
        firewall-cmd --reload 2>/dev/null || true
    fi
}

# 输出完成信息
print_finish() {
    echo ""
    echo "========================================"
    log_info "部署完成！"
    echo "========================================"
    echo ""
    echo "项目目录: $INSTALL_DIR"
    echo "日志目录: $INSTALL_DIR/logs"
    echo ""
    
    if [ -n "$SERVER_IP" ]; then
        echo "访问地址:"
        echo "  - http://$SERVER_IP"
        echo "  - http://$(curl -s ifconfig.me 2>/dev/null || echo 'YOUR_SERVER_IP')"
    else
        echo "访问地址: http://$(hostname -I | awk '{print $1}')"
    fi
    
    echo ""
    echo "常用命令:"
    echo "  查看日志: tail -f $INSTALL_DIR/logs/crawl.log"
    echo "  手动爬取: python3 $INSTALL_DIR/crawler.py"
    echo "  重启服务: pkill darkhttpd && darkhttpd $INSTALL_DIR --port 80 --daemon"
    echo ""
    echo "定时任务:"
    echo "  每 6 小时自动爬取数据"
    echo "  查看: cat /etc/cron.d/deal-crawler"
    echo ""
}

# 主函数
main() {
    echo "========================================"
    echo "Deal on Deal 轻量级部署"
    echo "========================================"
    echo ""
    
    check_root
    install_deps
    install_darkhttpd
    deploy_project
    init_data
    setup_cron
    start_services
    setup_firewall
    print_finish
}

main "$@"
