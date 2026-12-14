# -*- coding: utf-8 -*-
"""
方案 A：基于 watchdog 的文件变更监听 + 副本备份（Windows 推荐）

watchdog 在 Windows 上使用 WindowsApiObserver，内部封装了 Win32 API
ReadDirectoryChangesW —— 内核在有变更时才回调，零轮询、CPU 占用极低。

依赖: pip install watchdog
用法: python watch_backup_watchdog.py <文件路径> [-d 备份目录]
退出: Ctrl+C
"""
import argparse
import os
import shutil
import sys
import time
from datetime import datetime

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


def make_backup(src_path, backup_dir, reason):
    """把当前文件内容复制成带时间戳的副本。"""
    os.makedirs(backup_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    stem, ext = os.path.splitext(os.path.basename(src_path))
    dst = os.path.join(backup_dir, f"{stem}.{ts}{ext}")
    shutil.copy2(src_path, dst)
    print(f"[{datetime.now():%H:%M:%S}] 已保存副本 ({reason}): {dst}", flush=True)


class Handler(FileSystemEventHandler):
    def __init__(self, target, backup_dir):
        self.target = os.path.abspath(target)
        self.backup_dir = backup_dir
        self._last = 0.0  # 简易去抖：合并极短时间内触发的多次事件

    def _on_change(self, reason):
        # 编辑器保存时常触发多次事件，用 0.3s 去抖避免重复备份
        now = time.time()
        if now - self._last < 0.3:
            return
        self._last = now
        if os.path.exists(self.target):
            try:
                make_backup(self.target, self.backup_dir, reason)
            except (PermissionError, OSError) as e:
                # 文件可能正被写入/锁定，稍后重试一次
                time.sleep(0.2)
                try:
                    make_backup(self.target, self.backup_dir, reason + "-retry")
                except OSError as e2:
                    print(f"  副本保存失败: {e2}", flush=True)

    def on_modified(self, event):
        if not event.is_directory and os.path.abspath(event.src_path) == self.target:
            self._on_change("modified")

    def on_moved(self, event):
        # 很多编辑器采用“写临时文件→原子替换”的保存方式，会表现为 moved/created
        dest = getattr(event, "dest_path", None)
        if dest and os.path.abspath(dest) == self.target:
            self._on_change("replaced")

    def on_created(self, event):
        if not event.is_directory and os.path.abspath(event.src_path) == self.target:
            self._on_change("created")


def main():
    parser = argparse.ArgumentParser(description="基于 watchdog 的文件变更监听并保存副本，Ctrl+C 退出。")
    parser.add_argument("filepath", help="要监听的文件路径")
    parser.add_argument("-d", "--backup-dir", default=None,
                        help="副本存放目录（默认在源文件同级创建 <文件名>_backups）")
    args = parser.parse_args()

    target = os.path.abspath(args.filepath)
    backup_dir = args.backup_dir or os.path.join(
        os.path.dirname(target), os.path.splitext(os.path.basename(target))[0] + "_backups")
    watch_dir = os.path.dirname(target) or "."

    if not os.path.exists(target):
        print(f"警告: 目标文件当前不存在，将等待它被创建: {target}", flush=True)

    observer = Observer()  # Windows 上自动选用 WindowsApiObserver
    observer.schedule(Handler(target, backup_dir), watch_dir, recursive=False)
    observer.start()
    print(f"开始监听: {target}", flush=True)
    print(f"副本目录: {backup_dir}", flush=True)
    print("按 Ctrl+C 退出...", flush=True)

    try:
        while observer.is_alive():
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n收到 Ctrl+C，正在停止...", flush=True)
    finally:
        observer.stop()
        observer.join()
        print("已退出。", flush=True)


if __name__ == "__main__":
    main()
