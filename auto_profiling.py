#!/usr/bin/env python3

import os
import time
import subprocess
import sys
import argparse
from threading import Thread, Event
from datetime import datetime


class ServerManager:
    def __init__(self, args):
        self.stop_event = Event()
        self.server_process = None
        self.startup_complete = False
        self.args = args

    def run_server(self):
        """启动服务并实时记录日志"""

        # 删除旧日志文件
        if not self.args.auto_server or not self.args.nohup_server and os.path.exists(self.args.server_log):
            os.remove(self.args.server_log)
        if os.path.exists(self.args.log_file):
            os.remove(self.args.log_file)

        log_message(f"🚀 启动服务进程中......", self.args.log_file)
        log_message(f"🔹 服务日志输出到: {self.args.server_log}", self.args.log_file)
        
        self.server_process = subprocess.Popen(
            ["/bin/sh", self.args.server_script], 
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=1,  # 行缓冲
            universal_newlines=True,
            encoding='utf-8'
        )
        
        # 启动server日志写入线程
        if not self.args.nohup_server:
            Thread(
                target=self._capture_output,
                args=(self.server_process, self.args.server_log, \
                self.args.server_log_output_to_console), #根据需要是否需要将server-log打印到终端
                daemon=True
            ).start()
        
        # 启动启动状态监控线程
        Thread(
            target=self._check_startup,
            daemon=True
        ).start()
        
        return self.server_process

    def run_server_manual(self):
        """手动验证服务是否已启动"""
        if not check_file(self.args.server_log, "server_log_file"):
            sys.exit(1)
        if self.check_startup_complete():
            log_message(f"✅ 手动启动服务成功!", self.args.log_file)
        else:
            log_message(f"❌ log_file中未检测到服务启动成功!", self.args.log_file)
            sys.exit(1)

    def _capture_output(self, process_name, log_file, output_to_console=False):
        """捕获进程输出并写入日志"""
        with open(log_file, 'a') as log_f:
            while not self.stop_event.is_set():
                output = process_name.stdout.readline()
                if not output and process_name.poll() is not None:
                    break
                if output:
                    log_f.write(output)
                    log_f.flush()
                    if output_to_console:
                        sys.stdout.write(output)
                        sys.stdout.flush()

    def _check_startup(self):
        """监控服务启动状态"""
        start_time = time.time()
        log_message("⏳ 开始监控服务启动状态...", self.args.log_file)
        
        while not self.stop_event.is_set() and time.time() - start_time < self.args.startup_timeout:
            if self.check_startup_complete():
                elapsed = int(time.time() - start_time)
                log_message(f"✅ 服务启动成功! (耗时: {elapsed}s)", self.args.log_file) 
                return
            time.sleep(1)
        
        if not self.startup_complete:
            log_message(f"❌ 服务启动超时! (超过 {self.args.startup_timeout} 秒)", self.args.log_file)
            self.stop_event.set()

    def check_startup_complete(self):
        """检查服务是否启动完成"""
        target_strings = ["Application startup complete.", "Starting vLLM API server"]
        with open(self.args.server_log, 'r') as f:
            for line in f:
                if any(target in line for target in target_strings):
                    self.startup_complete = True
                    return True
        return False

    def start_benchmark(self):
        """启动 benchmark"""
        log_message(f"🔧 启动 benchmark: {self.args.bench_script}", self.args.log_file)
        try:
            benchmark_process = subprocess.Popen(
                ["/bin/sh", self.args.bench_script],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=1,
                universal_newlines=True,
                encoding='utf-8'
            )
            self.benchmark_log_writer = Thread(
                target=self._capture_output, 
                args=(benchmark_process, self.args.log_file, True), # benchmark的log输出到终端，设置 False 关闭
                daemon=True
            )
            self.benchmark_log_writer.start()
            if not self.args.enable_profiling:
                benchmark_process.wait()
        except Exception as e:
            log_message(f"❌ 启动 benchmark 失败: {str(e)}", self.args.log_file)

    def monitor_threshold(self):
        """监控日志中的请求阈值"""
        log_message(f"🔍 开始监控日志 (阈值: {self.args.threshold})", self.args.log_file)
        
        def follow(file):
            """实时跟踪日志文件变化"""
            file.seek(0, 2)  # 跳到文件末尾
            while True:
                line = file.readline()
                if not line:
                    time.sleep(0.1)
                    continue
                yield line
        
        try:
            with open(self.args.server_log, 'r') as f:
                for line in follow(f):
                    if "Running: " in line:
                        count = int(line.split("Running: ")[1].split()[0])
                        if count > self.args.threshold:
                            log_message(f"🚨 达到阈值! (Running={count})", self.args.log_file)
                            self.run_profiling() # 启动 采集 profiling 脚本
                            break
        except KeyboardInterrupt:
            log_message("🛑 手动终止监控", self.args.log_file)

    def run_profiling(self):
        """执行 profiling 采集"""
        log_message(f"🛠️ 开始执行 profiling 采集: {self.args.profile_script}", self.args.log_file)
        try:
            profiling_process = subprocess.Popen(
                ["/bin/sh", self.args.profile_script],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                bufsize=1,
                universal_newlines=True,
                encoding='utf-8'
            )
            profiling_log_writer = Thread(
                target=self._capture_output,
                args=(profiling_process, self.args.log_file, True),  # True表示同时输出到控制台
                daemon=True
            )
            profiling_log_writer.start()
            profiling_process.wait()

            log_message("✅ profiling 采集完成:\n", self.args.log_file)
        except subprocess.CalledProcessError as e:
            log_message(f"❌ profiling 采集失败: {e.stderr}", self.args.log_file)


# ========== 工具函数 ==========
def current_time():
    """获取当前格式化时间"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def log_message(message, log_file=None):
    """记录带时间戳的消息"""
    msg = f"{current_time()} {message}"
    print(msg)
    if log_file:
        with open(log_file, 'a') as f:
            f.write(msg + "\n")
            f.flush()  # 确保立即写入

def check_file(file_path, file_description):
    """检查文件是否存在"""
    try:
        return open(file_path, 'r')
    except FileNotFoundError:
        print(f"❌ 错误：{file_description}文件不存在 - {file_path}")
        return None


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description="自动化性能分析和监控脚本")
    
    # 基本配置
    parser.add_argument("--log-file", default="./output.log", help="日志文件路径")
    parser.add_argument("--server-log", default="./server.log", help="服务启动日志")
    parser.add_argument("--startup-timeout", type=int, default=500, 
                       help="服务启动超时时间（秒）")
    parser.add_argument("--threshold", type=int,
                       help="触发profiling的请求阈值")
    
    # 脚本配置
    parser.add_argument("--bench-script", required=True, 
                       help="预热脚本路径 (必须)")
    parser.add_argument("--server-script", 
                       help="服务启动脚本路径 (当auto-server为True时必需)")
    parser.add_argument("--profile-script", 
                       help="profiling脚本路径 (当enable-profiling为True时必需)")
    
    # 功能开关
    parser.add_argument("--auto-server", action="store_true", 
                       help="是否自动启动服务")
    parser.add_argument("--nohup-server", action="store_true", 
                       help="脚本中自带重定向输出")
    parser.add_argument("--enable-profiling", action="store_true", 
                       help="开启采集profiling工具")
    parser.add_argument("--server-log-output-to-console", action="store_true",
                       help="将server-log输出到终端中")
    
    args = parser.parse_args()
    
    # 参数验证
    if args.auto_server and not args.server_script:
        parser.error("开启 auto-server 为 True 时，必须提供 server-script")
        
    if args.enable_profiling:
        if not args.profile_script:
            parser.error("开启 enable-profiling 为 True 时，必须提供 profile-script")
        if not args.threshold:
             parser.error("开启 enable-profiling 为 True 时，必须提供 threshold")

    # 检查必须存在的脚本
    if not os.path.exists(args.bench_script):
        parser.error(f"Benchmark脚本不存在: {args.bench_script}")
    if args.server_script and not os.path.exists(args.server_script):
        parser.error(f"服务启动脚本不存在: {args.server_script}")
    if args.profile_script and not os.path.exists(args.profile_script):
        parser.error(f"Profiling脚本不存在: {args.profile_script}")
    
    return args


# ========== 主流程 ==========
def main() -> None:
    """主执行流程"""
    args = parse_args()
    manager = ServerManager(args)
    
    try:
        # 阶段1: 启动服务
        if args.auto_server:
            manager.run_server()
        else: # 手动拉起服务
            manager.run_server_manual()

        # 阶段2: 等待服务启动完成
        while not manager.stop_event.is_set():
            if manager.startup_complete:
                # 阶段3: 启动 benchmark 脚本
                print("执行benchmark脚本")
                manager.start_benchmark()
                
                # 阶段4: 开始监控阈值
                if args.enable_profiling:
                    manager.monitor_threshold()
                break
            time.sleep(3)

    except KeyboardInterrupt:
        log_message("🛑 收到中断信号，正在停止...", args.log_file)
    except Exception as e:
        log_message(f"❌ 主流程异常: {str(e)}", args.log_file)
    finally:
        manager.stop_event.set()
        if manager.server_process:
            manager.server_process.terminate()
            try:
                manager.server_process.wait(timeout=5)  # 等待进程结束
            except subprocess.TimeoutExpired:
                manager.server_process.kill()  # 强制终止
    log_message("🛑 profiling 程序结束", args.log_file)

if __name__ == "__main__":
    main()