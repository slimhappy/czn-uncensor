#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
卡厄思梦境 (ChaosZero Nightmare / czn) 国服 manifest.ssra 反和谐脚本

作用：对国服资源清单 manifest.ssra 里"指定"的简体中文 (zhs) 资源路径执行置空，
      使游戏加载国际服未和谐版本的美术 / 立绘 / 卡面 / 特效 / 模型等资源。

原理（已通过 manifest.ssra.bak -> manifest.ssra 的逐字节比对验证）：
  - manifest.ssra 里的资源路径是 '\0' 分隔的 ASCII 字符串。
  - "置空" = 把这些路径字符串的每个字符字节写成 0x00（结尾 '\0' 不变）。
  - 置空范围：所有含 '/zhs/' 的路径，除白名单外全部置空。
  - 白名单（保留，不置空）：
      顶层目录 ∈ {banner, subtitle, event, disaster, voice_text, buff, text}
      或路径以 local/collapse_text/ 开头
      或路径以 video/disaster/ 或 video/event/ 开头

用法：
  python reapply_czn.py [manifest.ssra 路径] [选项]
  不带参数运行时，自动处理「当前目录下的 manifest.ssra」。
  打包成 exe 后，把 exe 放到 gameres 目录双击即可。

选项：
  --out PATH        输出到指定文件（默认原地写回）
  --no-backup       不自动备份（默认在源文件旁生成带时间戳的 .bak）
  --dry-run         只统计、不写文件
  -q, --quiet       不逐条打印

示例：
  # 版本更新后，对新下发的 manifest.ssra 重新执行反和谐（自动备份）
  python reapply_czn.py "E:/WeGameApps/rail_apps/czn(2002460)/bin/appdata/prod/gameres/manifest.ssra"
  # 或直接把脚本 / exe 放到 gameres 目录，无参数运行
  python reapply_czn.py
"""

import sys
import os
import time
import shutil
import argparse

# 保留（不置空）的顶层目录
KEEP_TOP_DIRS = {'banner', 'subtitle', 'event', 'disaster', 'voice_text', 'buff', 'text'}
# 保留（不置空）的路径前缀
KEEP_PREFIXES = ('local/collapse_text/', 'video/disaster/', 'video/event/')


def should_blank(path: str) -> bool:
    """判断一条含 /zhs/ 的路径是否应被置空。"""
    top = path.split('/', 1)[0]
    if top in KEEP_TOP_DIRS:
        return False
    for p in KEEP_PREFIXES:
        if path.startswith(p):
            return False
    return True


def parse_null_strings(data: bytes):
    """
    扫描整个文件，提取所有以 '\0' 结尾、内容为可打印 ASCII 的字符串。
    返回 [(start, end, text)]，其中 [start, end) 是字符串的字符字节范围
    （不含结尾的 '\0'，即 data[end] == 0）。
    """
    n = len(data)
    result = []
    i = 0
    while i < n:
        b = data[i]
        if 0x20 <= b <= 0x7E:  # 可打印 ASCII
            j = i
            while j < n and 0x20 <= data[j] <= 0x7E:
                j += 1
            # 仅当后面紧跟 '\0' 才认定为一条路径字符串
            if j < n and data[j] == 0:
                result.append((i, j, data[i:j].decode('ascii')))
                i = j + 1
            else:
                i = j
        else:
            i += 1
    return result


def apply_patch(data: bytearray, strings, verbose=True):
    """按规则置空 zhs 路径，返回 (改动字节数, 置空条数, 保留条数)。"""
    changed = 0
    blanked = 0
    kept = 0
    for start, end, s in strings:
        if '/zhs/' not in s:
            continue
        if should_blank(s):
            for k in range(start, end):
                if data[k] != 0:
                    data[k] = 0
                    changed += 1
            blanked += 1
            if verbose:
                print('  [置空]', s)
        else:
            kept += 1
    return changed, blanked, kept


def main():
    ap = argparse.ArgumentParser(description='卡厄思梦境国服 manifest.ssra 反和谐脚本')
    ap.add_argument('manifest', nargs='?', default=None,
                    help='manifest.ssra 的路径（默认：当前目录下的 manifest.ssra）')
    ap.add_argument('--out', help='输出文件路径（默认原地写回）')
    ap.add_argument('--no-backup', action='store_true', help='不自动备份')
    ap.add_argument('--dry-run', action='store_true', help='只统计不写文件')
    ap.add_argument('-q', '--quiet', action='store_true', help='不逐条打印')
    args = ap.parse_args()

    src = args.manifest or os.path.join(os.getcwd(), 'manifest.ssra')
    if not os.path.isfile(src):
        print(f'[错误] 文件不存在: {src}')
        print('提示：请把本程序放到 gameres 目录下运行，或手动指定 manifest.ssra 路径。')
        if getattr(sys, 'frozen', False):
            input('按回车键退出...')
        sys.exit(1)

    with open(src, 'rb') as f:
        raw = f.read()
    data = bytearray(raw)

    strings = parse_null_strings(data)
    total_zhs = sum(1 for _, _, s in strings if '/zhs/' in s)

    # exe 双击运行时默认静默（不逐条打印 5978 条路径），只显示统计摘要
    verbose = not args.quiet and not getattr(sys, 'frozen', False)
    changed, blanked, kept = apply_patch(data, strings, verbose=verbose)

    print(f'[统计] 文件大小: {len(raw)} 字节')
    print(f'[统计] 含 /zhs/ 的路径: {total_zhs} 条')
    print(f'[统计] 置空: {blanked} 条, 保留: {kept} 条, 改动字节: {changed}')

    if args.dry_run:
        print('[dry-run] 未写文件。')
        return

    out = args.out or src
    if out == src and not args.no_backup:
        stamp = time.strftime('%Y%m%d_%H%M%S')
        bak = f'{src}.bak.{stamp}'
        shutil.copyfile(src, bak)
        print(f'[备份] 已备份到: {bak}')

    with open(out, 'wb') as f:
        f.write(data)
    print(f'[完成] 已写入: {out}')

    # exe 双击运行时停留，避免控制台一闪而过
    if getattr(sys, 'frozen', False):
        try:
            input('\n处理完成，按回车键退出...')
        except EOFError:
            pass


if __name__ == '__main__':
    main()
