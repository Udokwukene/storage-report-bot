import os
import shutil
import json
import hashlib
import tempfile
import platform
import argparse
import sys
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

import psutil
import humanize
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from rich.prompt import Confirm, Prompt

console = Console()

class StorageReportBot:
    """
    Pure Storage Scanner - No CPU/RAM monitoring
    Focus: Disk space, large files, temp cleanup, duplicates
    """

    def __init__(self):
        self.report_data = {
            'timestamp': datetime.now().isoformat(),
            'system': platform.system(),
            'disk_info': [],
            'large_files': [],
            'temp_cleanup': {},
            'browser_cache': {},
            'duplicates': [],
            'top_directories': [],
            'old_files': [],
        }
        self.console = Console()

    def format_size(self, size_bytes):
        if size_bytes == 0:
            return "0 B"
        return humanize.naturalsize(size_bytes, binary=True)

    def get_default_scan_path(self):
        return os.path.expanduser("~")

    def get_system_roots(self):
        system = platform.system()
        if system == "Windows":
            drives = []
            for drive_letter in range(65, 91):
                drive = f"{chr(drive_letter)}:\\\\"
                if os.path.exists(drive):
                    drives.append(drive)
            return drives if drives else ['C:\\\\']
        else:
            return ['/']

    def get_disk_usage(self):
        disk_info = []
        for partition in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disk_info.append({
                    'device': partition.device,
                    'mountpoint': partition.mountpoint,
                    'fstype': partition.fstype,
                    'total': usage.total,
                    'used': usage.used,
                    'free': usage.free,
                    'percent': usage.percent
                })
            except (PermissionError, OSError):
                continue
        return disk_info

    def get_directory_size(self, path):
        total = 0
        try:
            for entry in os.scandir(path):
                if entry.is_file(follow_symlinks=False):
                    try:
                        total += entry.stat(follow_symlinks=False).st_size
                    except:
                        pass
                elif entry.is_dir(follow_symlinks=False):
                    total += self.get_directory_size(entry.path)
        except:
            pass
        return total

    def scan_large_files(self, path=None, min_size_mb=50, max_files=100):
        if path is None:
            path = self.get_default_scan_path()

        min_size = min_size_mb * 1024 * 1024
        large_files = []

        skip_dirs = {
            'Windows': ['Windows', 'Program Files', 'Program Files (x86)', 'ProgramData', 
                       '$Recycle.Bin', 'System Volume Information'],
            'Linux': ['proc', 'sys', 'dev', 'run', 'boot', 'snap'],
            'Darwin': ['System', '.Trash']
        }

        system = platform.system()
        skip_list = skip_dirs.get(system, [])

        self.console.print(f"[cyan]Scanning for files >{min_size_mb}MB...[/cyan]")

        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in skip_list and not d.startswith('.')]

            for file in files:
                try:
                    file_path = os.path.join(root, file)
                    size = os.path.getsize(file_path)
                    if size >= min_size:
                        large_files.append({
                            'path': file_path,
                            'size': size,
                            'modified': datetime.fromtimestamp(
                                os.path.getmtime(file_path)
                            ).strftime('%Y-%m-%d %H:%M'),
                            'days_old': (datetime.now() - datetime.fromtimestamp(
                                os.path.getmtime(file_path)
                            )).days
                        })
                except:
                    continue

                if len(large_files) >= max_files * 2:
                    break

            if len(large_files) >= max_files * 2:
                break

        large_files.sort(key=lambda x: x['size'], reverse=True)
        return large_files[:max_files]

    def scan_top_directories(self, path=None, top_n=20):
        if path is None:
            path = self.get_default_scan_path()

        dir_sizes = []
        try:
            for entry in os.scandir(path):
                if entry.is_dir(follow_symlinks=False):
                    try:
                        size = self.get_directory_size(entry.path)
                        dir_sizes.append({'path': entry.path, 'size': size, 'name': entry.name})
                    except:
                        pass
        except:
            pass

        dir_sizes.sort(key=lambda x: x['size'], reverse=True)
        return dir_sizes[:top_n]

    def find_temp_locations(self):
        temp_locations = {}
        system = platform.system()

        if system == 'Windows':
            local_appdata = os.path.expandvars('%LOCALAPPDATA%')
            windir = os.path.expandvars('%WINDIR%')

            temp_locations = {
                'system_temp': tempfile.gettempdir(),
                'windows_temp': os.path.expandvars('%TEMP%'),
                'windows_prefetch': os.path.join(windir, 'Prefetch'),
                'recent_items': os.path.join(local_appdata, 'Microsoft', 'Windows', 'Recent'),
                'thumbnail_cache': os.path.join(local_appdata, 'Microsoft', 'Windows', 'Explorer'),
                'pip_cache': os.path.join(local_appdata, 'pip', 'cache'),
                'npm_cache': os.path.join(local_appdata, 'npm-cache'),
                'crash_dumps': os.path.join(local_appdata, 'CrashDumps'),
                'wer_reports': os.path.join(local_appdata, 'Microsoft', 'Windows', 'WER'),
            }

            browser_paths = {
                'chrome_cache': os.path.join(local_appdata, 'Google', 'Chrome', 'User Data', 'Default', 'Cache'),
                'chrome_code_cache': os.path.join(local_appdata, 'Google', 'Chrome', 'User Data', 'Default', 'Code Cache'),
                'edge_cache': os.path.join(local_appdata, 'Microsoft', 'Edge', 'User Data', 'Default', 'Cache'),
                'firefox_cache': os.path.join(local_appdata, 'Mozilla', 'Firefox', 'Profiles'),
                'brave_cache': os.path.join(local_appdata, 'BraveSoftware', 'Brave-Browser', 'User Data', 'Default', 'Cache'),
            }
            temp_locations.update(browser_paths)

        elif system == 'Linux':
            temp_locations = {
                'system_temp': tempfile.gettempdir(),
                'user_cache': os.path.expanduser('~/.cache'),
                'pip_cache': os.path.expanduser('~/.cache/pip'),
                'thumbnail_cache': os.path.expanduser('~/.cache/thumbnails'),
            }
        elif system == 'Darwin':
            temp_locations = {
                'system_temp': tempfile.gettempdir(),
                'user_caches': os.path.expanduser('~/Library/Caches'),
                'pip_cache': os.path.expanduser('~/Library/Caches/pip'),
            }

        results = {}
        for name, path in temp_locations.items():
            if os.path.exists(path):
                try:
                    size = self.get_directory_size(path)
                    file_count = sum(1 for _, _, files in os.walk(path) for _ in files)
                    results[name] = {'path': path, 'size': size, 'file_count': file_count}
                except:
                    results[name] = {'path': path, 'size': 0, 'file_count': 0, 'error': 'Access denied'}
            else:
                results[name] = {'path': path, 'size': 0, 'file_count': 0, 'error': 'Not found'}
        return results

    def find_old_files(self, path=None, days_old=30, min_size_mb=1):
        if path is None:
            path = self.get_default_scan_path()

        min_size = min_size_mb * 1024 * 1024
        cutoff = datetime.now() - timedelta(days=days_old)
        old_files = []

        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if not d.startswith('.')]

            for file in files:
                try:
                    file_path = os.path.join(root, file)
                    stat = os.stat(file_path)
                    access_time = datetime.fromtimestamp(stat.st_atime)
                    size = stat.st_size

                    if access_time < cutoff and size >= min_size:
                        old_files.append({
                            'path': file_path,
                            'size': size,
                            'last_access': access_time.strftime('%Y-%m-%d'),
                            'days_old': (datetime.now() - access_time).days
                        })
                except:
                    continue

        old_files.sort(key=lambda x: x['size'], reverse=True)
        return old_files[:50]

    def advanced_cleanup(self, dry_run=True, days_old=7):
        cleaned = {'total_freed': 0, 'items_removed': 0, 'details': [], 'categories': defaultdict(int)}
        system = platform.system()

        # System temp
        temp_dirs = [tempfile.gettempdir()]
        if system == 'Windows':
            temp_dirs.extend([
                os.path.expandvars('%TEMP%'),
                os.path.join(os.path.expandvars('%WINDIR%'), 'Temp'),
            ])

        for temp_dir in temp_dirs:
            if os.path.exists(temp_dir):
                try:
                    for item in os.listdir(temp_dir):
                        item_path = os.path.join(temp_dir, item)
                        try:
                            if os.path.isfile(item_path):
                                if datetime.now().timestamp() - os.path.getmtime(item_path) < 3600:
                                    continue
                                size = os.path.getsize(item_path)
                                if not dry_run:
                                    os.remove(item_path)
                                cleaned['total_freed'] += size
                                cleaned['items_removed'] += 1
                                cleaned['categories']['temp_files'] += size
                        except:
                            pass
                except:
                    pass

        # Browser caches
        browser_caches = self.find_browser_caches()
        for browser, info in browser_caches.items():
            if 'error' not in info and info['size'] > 0:
                try:
                    size = self.get_directory_size(info['path'])
                    if not dry_run:
                        shutil.rmtree(info['path'], ignore_errors=True)
                        os.makedirs(info['path'], exist_ok=True)
                    cleaned['total_freed'] += size
                    cleaned['items_removed'] += 1
                    cleaned['categories']['browser_cache'] += size
                except:
                    pass

        # Thumbnail cache
        thumb_paths = []
        if system == 'Windows':
            thumb_paths = [os.path.join(os.path.expandvars('%LOCALAPPDATA%'), 'Microsoft', 'Windows', 'Explorer')]
        elif system == 'Linux':
            thumb_paths = [os.path.expanduser('~/.cache/thumbnails')]

        for path in thumb_paths:
            if os.path.exists(path):
                try:
                    size = self.get_directory_size(path)
                    if not dry_run:
                        shutil.rmtree(path, ignore_errors=True)
                        os.makedirs(path, exist_ok=True)
                    cleaned['total_freed'] += size
                    cleaned['items_removed'] += 1
                    cleaned['categories']['thumbnails'] += size
                except:
                    pass

        # Recycle Bin
        if system == 'Windows':
            for drive in self.get_system_roots():
                rb_path = os.path.join(drive, '$Recycle.Bin')
                if os.path.exists(rb_path):
                    try:
                        for item in os.listdir(rb_path):
                            item_path = os.path.join(rb_path, item)
                            try:
                                if os.path.isfile(item_path):
                                    size = os.path.getsize(item_path)
                                    if not dry_run:
                                        os.remove(item_path)
                                else:
                                    size = self.get_directory_size(item_path)
                                    if not dry_run:
                                        shutil.rmtree(item_path, ignore_errors=True)
                                cleaned['total_freed'] += size
                                cleaned['items_removed'] += 1
                                cleaned['categories']['recycle_bin'] += size
                            except:
                                pass
                    except:
                        pass

        return cleaned

    def find_browser_caches(self):
        home = os.path.expanduser('~')
        system = platform.system()
        browsers = {}

        if system == 'Windows':
            local_appdata = os.path.expandvars('%LOCALAPPDATA%')
            browsers = {
                'Chrome': os.path.join(local_appdata, 'Google', 'Chrome', 'User Data', 'Default', 'Cache'),
                'Chrome_CodeCache': os.path.join(local_appdata, 'Google', 'Chrome', 'User Data', 'Default', 'Code Cache'),
                'Edge': os.path.join(local_appdata, 'Microsoft', 'Edge', 'User Data', 'Default', 'Cache'),
                'Firefox': os.path.join(local_appdata, 'Mozilla', 'Firefox', 'Profiles'),
                'Brave': os.path.join(local_appdata, 'BraveSoftware', 'Brave-Browser', 'User Data', 'Default', 'Cache'),
            }
        elif system == 'Darwin':
            browsers = {
                'Chrome': os.path.join(home, 'Library', 'Caches', 'Google', 'Chrome'),
                'Safari': os.path.join(home, 'Library', 'Caches', 'com.apple.Safari'),
                'Firefox': os.path.join(home, 'Library', 'Caches', 'Firefox'),
            }
        elif system == 'Linux':
            browsers = {
                'Chrome': os.path.join(home, '.cache', 'google-chrome'),
                'Chromium': os.path.join(home, '.cache', 'chromium'),
                'Firefox': os.path.join(home, '.cache', 'mozilla'),
                'Brave': os.path.join(home, '.cache', 'BraveSoftware'),
            }

        results = {}
        for browser, path in browsers.items():
            if os.path.exists(path):
                try:
                    size = self.get_directory_size(path)
                    results[browser] = {'path': path, 'size': size}
                except:
                    results[browser] = {'path': path, 'size': 0, 'error': 'Access denied'}
            else:
                results[browser] = {'path': path, 'size': 0, 'error': 'Not installed'}
        return results

    def find_duplicates(self, path=None, min_size_mb=10, max_files=2000):
        if path is None:
            path = self.get_default_scan_path()

        hashes = defaultdict(list)
        min_size = min_size_mb * 1024 * 1024
        scanned = 0

        skip_dirs = {
            'Windows': ['Windows', 'Program Files', 'Program Files (x86)', 'ProgramData'],
            'Linux': ['proc', 'sys', 'dev', 'run', 'boot'],
            'Darwin': ['System', 'Library']
        }
        skip_list = skip_dirs.get(platform.system(), [])

        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in skip_list and not d.startswith('.')]

            for file in files:
                if scanned >= max_files:
                    break
                file_path = os.path.join(root, file)
                try:
                    size = os.path.getsize(file_path)
                    if size < min_size:
                        continue

                    with open(file_path, 'rb') as f:
                        file_hash = hashlib.md5(f.read(4096) + str(size).encode()).hexdigest()

                    hashes[file_hash].append({'path': file_path, 'size': size})
                    scanned += 1
                except:
                    continue

        duplicates = []
        for file_hash, files in hashes.items():
            if len(files) > 1:
                duplicates.append({
                    'hash': file_hash,
                    'count': len(files),
                    'total_size': sum(f['size'] for f in files),
                    'files': files
                })

        duplicates.sort(key=lambda x: x['total_size'], reverse=True)
        return duplicates[:10]

    def generate_full_report(self, scan_path=None, include_system=False, min_size_mb=50):
        if scan_path is None:
            scan_path = self.get_default_scan_path()

        self.console.print(Panel.fit(
            "[bold blue]STORAGE REPORT BOT[/bold blue]\n"
            f"[dim]{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {platform.system()} | {scan_path}[/dim]",
            border_style="blue"
        ))

        # Disk Usage
        self.console.print("\n[bold green]DISK USAGE[/bold green]")
        disk_table = Table(box=box.ROUNDED, show_header=True)
        disk_table.add_column("Device", style="cyan")
        disk_table.add_column("Mount", style="magenta")
        disk_table.add_column("Total", justify="right")
        disk_table.add_column("Used", justify="right")
        disk_table.add_column("Free", justify="right")
        disk_table.add_column("Usage", justify="right")

        disk_info = self.get_disk_usage()
        self.report_data['disk_info'] = disk_info

        for disk in disk_info:
            usage_color = "red" if disk['percent'] > 90 else "yellow" if disk['percent'] > 70 else "green"
            disk_table.add_row(
                disk['device'], disk['mountpoint'],
                self.format_size(disk['total']), self.format_size(disk['used']),
                self.format_size(disk['free']),
                f"[{usage_color}]{disk['percent']}%[/{usage_color}]"
            )
        self.console.print(disk_table)

        # Top Directories
        self.console.print("\n[bold green]TOP SPACE CONSUMERS[/bold green]")
        dir_table = Table(box=box.ROUNDED, show_header=True)
        dir_table.add_column("Rank", justify="center", width=6)
        dir_table.add_column("Directory", style="cyan")
        dir_table.add_column("Size", justify="right")
        dir_table.add_column("Bar", width=20)

        try:
            top_dirs = self.scan_top_directories(scan_path)
        except:
            top_dirs = []

        self.report_data['top_directories'] = top_dirs

        if top_dirs:
            max_size = top_dirs[0]['size'] if top_dirs else 1
            for i, dir_info in enumerate(top_dirs[:15], 1):
                bar_width = int((dir_info['size'] / max_size) * 20) if max_size > 0 else 0
                bar = "█" * bar_width + "░" * (20 - bar_width)
                display_path = dir_info['path'][-50:] if len(dir_info['path']) > 50 else dir_info['path']
                dir_table.add_row(str(i), display_path, self.format_size(dir_info['size']), f"[blue]{bar}[/blue]")
        else:
            dir_table.add_row("-", "No data", "-", "")
        self.console.print(dir_table)

        # Large Files
        self.console.print(f"\n[bold green]LARGE FILES (>{min_size_mb}MB)[/bold green]")
        file_table = Table(box=box.ROUNDED, show_header=True)
        file_table.add_column("Size", justify="right")
        file_table.add_column("Modified", style="dim")
        file_table.add_column("Days", justify="right")
        file_table.add_column("Path", style="cyan")

        try:
            large_files = self.scan_large_files(scan_path, min_size_mb)
        except:
            large_files = []

        self.report_data['large_files'] = large_files

        for file_info in large_files[:20]:
            display_path = file_info['path'][-60:] if len(file_info['path']) > 60 else file_info['path']
            age_color = "red" if file_info.get('days_old', 0) > 365 else "yellow" if file_info.get('days_old', 0) > 180 else "dim"
            file_table.add_row(
                self.format_size(file_info['size']),
                file_info['modified'],
                f"[{age_color}]{file_info.get('days_old', '-')}d[/{age_color}]",
                display_path
            )

        if not large_files:
            file_table.add_row("-", "-", "-", "No files found")
        self.console.print(file_table)

        # Temp & Caches
        self.console.print("\n[bold green]TEMPORARY FILES & CACHES[/bold green]")
        temp_table = Table(box=box.ROUNDED, show_header=True)
        temp_table.add_column("Type", style="yellow")
        temp_table.add_column("Path", style="cyan")
        temp_table.add_column("Size", justify="right")
        temp_table.add_column("Files", justify="right")
        temp_table.add_column("Status", style="dim")

        temp_locations = self.find_temp_locations()
        self.report_data['temp_cleanup'] = temp_locations

        total_temp = 0
        for name, info in temp_locations.items():
            total_temp += info.get('size', 0)
            status = info.get('error', 'OK')
            status_color = "red" if 'error' in info else "green"
            display_path = info['path'][-40:] if len(info['path']) > 40 else info['path']
            temp_table.add_row(
                name.replace('_', ' ').title(),
                display_path,
                self.format_size(info['size']),
                str(info.get('file_count', 'N/A')),
                f"[{status_color}]{status}[/{status_color}]"
            )

        temp_table.add_row("[bold]TOTAL RECOVERABLE[/bold]", "", f"[bold red]{self.format_size(total_temp)}[/bold red]", "", "", style="bold")
        self.console.print(temp_table)

        # Browser Caches
        self.console.print("\n[bold green]BROWSER CACHES[/bold green]")
        browser_table = Table(box=box.ROUNDED, show_header=True)
        browser_table.add_column("Browser", style="magenta")
        browser_table.add_column("Cache Path", style="cyan")
        browser_table.add_column("Size", justify="right")
        browser_table.add_column("Status", style="dim")

        browser_caches = self.find_browser_caches()
        self.report_data['browser_cache'] = browser_caches

        total_browser = 0
        for browser, info in browser_caches.items():
            total_browser += info.get('size', 0)
            status = info.get('error', 'Found')
            status_color = "red" if 'error' in info else "green"
            display_path = info['path'][-50:] if len(info['path']) > 50 else info['path']
            browser_table.add_row(browser, display_path, self.format_size(info['size']), f"[{status_color}]{status}[/{status_color}]")

        browser_table.add_row("[bold]TOTAL[/bold]", "", f"[bold red]{self.format_size(total_browser)}[/bold red]", "", style="bold")
        self.console.print(browser_table)

        # Old Files
        self.console.print("\n[bold green]OLD FILES (Not accessed in 30+ days)[/bold green]")
        old_table = Table(box=box.ROUNDED, show_header=True)
        old_table.add_column("Size", justify="right")
        old_table.add_column("Last Access", style="dim")
        old_table.add_column("Days", justify="right")
        old_table.add_column("Path", style="cyan")

        try:
            old_files = self.find_old_files(scan_path, days_old=30)
        except:
            old_files = []

        self.report_data['old_files'] = old_files

        for file_info in old_files[:15]:
            display_path = file_info['path'][-50:] if len(file_info['path']) > 50 else file_info['path']
            old_table.add_row(
                self.format_size(file_info['size']),
                file_info['last_access'],
                str(file_info['days_old']),
                display_path
            )

        if not old_files:
            old_table.add_row("-", "-", "-", "No old files found")
        self.console.print(old_table)

        # Duplicates
        self.console.print("\n[bold green]DUPLICATE FILES[/bold green]")

        try:
            duplicates = self.find_duplicates(scan_path, min_size_mb=50)
        except:
            duplicates = []

        self.report_data['duplicates'] = duplicates

        if duplicates:
            dup_table = Table(box=box.ROUNDED, show_header=True)
            dup_table.add_column("Group", justify="center", width=6)
            dup_table.add_column("Files", justify="center")
            dup_table.add_column("Wasted Space", justify="right")
            dup_table.add_column("Example Files", style="cyan")

            for i, dup in enumerate(duplicates[:10], 1):
                wasted = dup['total_size'] - (dup['total_size'] // dup['count'])
                example = dup['files'][0]['path'][-40:] + "..." if len(dup['files'][0]['path']) > 40 else dup['files'][0]['path']
                dup_table.add_row(str(i), str(dup['count']), f"[yellow]{self.format_size(wasted)}[/yellow]", example)
            self.console.print(dup_table)
        else:
            self.console.print("[dim]No large duplicates found.[/dim]")

        # Summary
        total_wasted = total_temp + total_browser
        for dup in duplicates:
            total_wasted += dup['total_size'] - (dup['total_size'] // dup['count'])

        self.console.print(Panel(
            f"[bold]POTENTIAL SPACE RECOVERY:[/bold] [bold green]{self.format_size(total_wasted)}[/bold green]\n"
            f"[dim]Run with --cleanup flag to clean temp files and caches[/dim]",
            border_style="green"
        ))

        return self.report_data

    def run_advanced_cleanup(self, dry_run=True):
        self.console.print(Panel.fit(
            f"[bold {'yellow' if dry_run else 'red'}]"
            f"{'ADVANCED CLEANUP - DRY RUN' if dry_run else 'ADVANCED CLEANUP - LIVE'}"
            f"[/bold {'yellow' if dry_run else 'red'}]",
            border_style="yellow" if dry_run else "red"
        ))

        results = self.advanced_cleanup(dry_run=dry_run)

        summary_table = Table(box=box.ROUNDED, title="Cleanup Summary")
        summary_table.add_column("Category", style="cyan")
        summary_table.add_column("Space Freed", justify="right")

        for category, size in sorted(results['categories'].items(), key=lambda x: x[1], reverse=True):
            summary_table.add_row(
                category.replace('_', ' ').title(),
                f"[green]{self.format_size(size)}[/green]"
            )

        summary_table.add_row(
            "[bold]TOTAL[/bold]",
            f"[bold green]{self.format_size(results['total_freed'])}[/bold green]",
            style="bold"
        )

        self.console.print(summary_table)
        self.console.print(f"\n[bold]Items processed:[/bold] {results['items_removed']}")

        if dry_run:
            self.console.print("\n[yellow]This was a dry run. No files were actually deleted.[/yellow]")
            self.console.print("[dim]Run with --cleanup-live to actually delete files.[/dim]")
        else:
            self.console.print("\n[green]Cleanup completed![/green]")

        return results

    def export_report(self, filename='storage_report.json'):
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(self.report_data, f, indent=2, default=str)
            self.console.print(f"\n[green]Report exported to {filename}[/green]")
        except Exception as e:
            self.console.print(f"\n[red]Failed to export: {e}[/red]")


def interactive_menu():
    console = Console()
    bot = StorageReportBot()

    while True:
        console.print(Panel.fit(
            "[bold blue]STORAGE REPORT BOT[/bold blue]\n"
            "[dim]Advanced Storage Scanner[/dim]",
            border_style="blue"
        ))

        console.print("""
[1] Quick Scan (My User Folder)
[2] Full PC Scan (All Drives)
[3] Scan Specific Folder
[4] Preview Cleanup (Dry Run - Safe)
[5] Run Live Cleanup (Deletes Files!)
[6] Export Report to JSON
[7] Exit
        """)

        choice = Prompt.ask("Enter your choice", choices=["1", "2", "3", "4", "5", "6", "7"], default="1")

        if choice == "1":
            bot.generate_full_report()

        elif choice == "2":
            if Confirm.ask("This will scan ALL drives including system files. Continue?", default=True):
                for drive in bot.get_system_roots():
                    console.print(f"\n[bold cyan]Scanning {drive}...[/bold cyan]")
                    bot.generate_full_report(scan_path=drive, include_system=True)

        elif choice == "3":
            folder = Prompt.ask("Enter folder path to scan (e.g., C:\\\\Users\\\\Kene\\\\Downloads)")
            if os.path.exists(folder):
                min_size = int(Prompt.ask("Minimum file size in MB", default="50"))
                bot.generate_full_report(scan_path=folder, min_size_mb=min_size)
            else:
                console.print("[red]Folder not found![/red]")

        elif choice == "4":
            bot.run_advanced_cleanup(dry_run=True)

        elif choice == "5":
            if Confirm.ask("[bold red]This will PERMANENTLY DELETE files! Are you sure?[/bold red]", default=False):
                bot.run_advanced_cleanup(dry_run=False)

        elif choice == "6":
            bot.export_report()

        elif choice == "7":
            console.print("[green]Goodbye![/green]")
            break

        console.print("\n" + "="*60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Storage Report Bot - Advanced Storage Scanner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python storage_bot.py                    # Interactive menu
  python storage_bot.py --scan C:\\\\Users\\\\Kene    # Scan specific folder
  python storage_bot.py --full             # Full PC scan
  python storage_bot.py --cleanup        # Preview cleanup (dry run)
  python storage_bot.py --cleanup-live   # Actually clean files!
  python storage_bot.py --export         # Export report to JSON
        """
    )

    parser.add_argument('--scan', type=str, help='Scan a specific folder path')
    parser.add_argument('--full', action='store_true', help='Full PC scan (all drives)')
    parser.add_argument('--min-size', type=int, default=50, help='Minimum file size in MB (default: 50)')
    parser.add_argument('--cleanup', action='store_true', help='Preview cleanup (dry run)')
    parser.add_argument('--cleanup-live', action='store_true', help='Actually clean files (DANGER!)')
    parser.add_argument('--export', action='store_true', help='Export report to JSON')
    parser.add_argument('--old-days', type=int, default=30, help='Days to consider files old (default: 30)')

    args = parser.parse_args()

    bot = StorageReportBot()

    if len(sys.argv) == 1:
        interactive_menu()
        return

    if args.cleanup_live:
        bot.run_advanced_cleanup(dry_run=False)
    elif args.cleanup:
        bot.run_advanced_cleanup(dry_run=True)
    elif args.scan:
        if os.path.exists(args.scan):
            bot.generate_full_report(scan_path=args.scan, min_size_mb=args.min_size)
        else:
            print(f"Error: Path '{args.scan}' not found!")
    elif args.full:
        for drive in bot.get_system_roots():
            console.print(f"\n[bold cyan]Scanning {drive}...[/bold cyan]")
            bot.generate_full_report(scan_path=drive, include_system=True, min_size_mb=args.min_size)
    else:
        bot.generate_full_report(min_size_mb=args.min_size)

    if args.export:
        bot.export_report()


if __name__ == "__main__":
    main()