import subprocess
import sys
import time
import atexit
import os
import urllib.request

# ================= 配置区域 =================
chrome_path = r"E:\chrome_selenium\chrome-win64\chrome.exe"
user_data_dir = r"E:\chrome_selenium"

CHROME_CMD = [
    r"E:\chrome_selenium\chrome-win64\chrome.exe",
    "--remote-debugging-port=9234",
    rf"--user-data-dir={user_data_dir}",
    "--ignore-ssl-errors=yes",
    "--disable-infobars",
    "--ignore-certificate-errors",
    "--proxy-server=http://127.0.0.1:8080",
    "--disable-background-networking",
    "--disable-sync"
]

SCRIPT_PATH = "./proxy_script.py" 
MITMDUMP_CMD = [
    "mitmdump",
    "-s", SCRIPT_PATH,
    "-q"
]
# ============================================

# 全局只记录 mitmdump 进程，因为退出时不需要关闭 Chrome
mitm_process = None

def is_chrome_running(port=9234):
    """检测 Chrome 的远程调试端口是否已经开启"""
    try:
        url = f"http://127.0.0.1:{port}/json/version"
        # 设置较短的超时时间，避免卡死
        req = urllib.request.urlopen(url, timeout=2)
        return req.status == 200
    except Exception:
        return False

def cleanup():
    """程序退出时，只关闭 mitmdump，保留 Chrome 窗口"""
    print("\n[清理] 正在关闭 mitmdump 监听程序...")
    global mitm_process
    if mitm_process and mitm_process.poll() is None:
        print(f"  -> 正在终止 mitmdump (PID: {mitm_process.pid})")
        mitm_process.terminate()
        try:
            mitm_process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            mitm_process.kill()
    print("[清理] mitmdump 已关闭。")
    print(" 提示: Chrome 浏览器窗口已保留，未被关闭。")

atexit.register(cleanup)

def main():
    global mitm_process

    # ================= 1. 检测并启动/复用 Chrome =================
    print("[1/2] 正在检测 Chrome 调试端口 (9234)...")
    if is_chrome_running(9234):
        print(" 检测到 Chrome 已在运行，直接复用现有浏览器窗口！")
    else:
        print(" 未检测到运行中的 Chrome，正在启动新窗口...")
        try:
            subprocess.Popen(CHROME_CMD)
            print(" Chrome 已启动。")
            time.sleep(2.5) 
        except FileNotFoundError:
            print(" 错误: 找不到 chrome.exe。请检查 Chrome 路径。")
            return

    # ================= 2. 启动 mitmdump =================
    print("[2/2] 正在启动 mitmdump 监听程序...")
    try:
        if not os.path.exists(SCRIPT_PATH):
            print(f" 警告: 找不到脚本 '{SCRIPT_PATH}'，请检查路径。")
        
        # 启动 mitmdump，并将 stderr 丢弃，彻底屏蔽 ConnectionResetError 等底层报错
        mitm_process = subprocess.Popen(
            MITMDUMP_CMD, 
            stderr=subprocess.DEVNULL  # 屏蔽所有报错输出到终端
        )
        print(" mitmdump 已启动并开始监听。")
    except FileNotFoundError:
        print(" 错误: 找不到 mitmdump 命令。请确保已安装 mitmproxy。")
        return
    
    # ================= 3. 保持运行并监控 =================
    try:
        while True:
            time.sleep(1)
            # 只监控 mitmdump 是否意外退出
            if mitm_process.poll() is not None:
                print("\n 检测到 mitmdump 进程已意外退出。")
                break
    except KeyboardInterrupt:
        print("\n\n 检测到 Ctrl+C，正在执行退出流程...")
    finally:
        cleanup()

if __name__ == "__main__":
    main()


