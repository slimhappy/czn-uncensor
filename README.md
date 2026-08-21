# 卡厄思梦境（ChaosZero Nightmare）国服反和谐工具

对国服资源清单 `manifest.ssra` 中"指定"的简体中文（`/zhs/`）资源路径执行**字节置零**，
使游戏加载国际服未和谐版本的美术 / 立绘 / 卡面 / 特效 / 模型 / 背景等资源。

> 仅做本地资源清单处理，不修改、不下载任何游戏文件。

## 原理

`manifest.ssra` 是官方 CDN 下发的资源清单（SSRA 格式），记录每个资源路径 → 所在分块
（`.ssrc`）的偏移 / 大小 / 哈希。里面的资源路径是 `\0` 分隔的 ASCII 字符串。

- **置空**：把目标路径字符串的每个字符字节写成 `0x00`（结尾 `\0` 保持不变）。
  置空后游戏在该路径找不到国服资源，会 fallback 加载国际服未和谐版本。
- **白名单**（保留，不置空）：
  - 顶层目录 ∈ `{banner, subtitle, event, disaster, voice_text, buff, text}`
  - 路径以 `local/collapse_text/` 开头
  - 路径以 `video/disaster/` 或 `video/event/` 开头

该规则已通过对 `manifest.ssra.bak → manifest.ssra` 的逐字节比对验证，100% 复现了
一次真实的替换操作。

## 使用方式

### 方式一：Python 脚本

```bash
# 指定 manifest 路径（自动备份）
python reapply_czn.py "E:/WeGameApps/rail_apps/czn(2002460)/bin/appdata/prod/gameres/manifest.ssra"

# 或把脚本放到 gameres 目录，无参数运行
python reapply_czn.py
```

### 方式二：exe 小程序（推荐）

把 `reapply_czn.exe` 放到 `gameres` 目录：

```
E:\WeGameApps\rail_apps\czn(2002460)\bin\appdata\prod\gameres\
```

双击运行即可，自动处理当前目录下的 `manifest.ssra`，处理完会停留提示按回车退出。

## 命令行选项

| 选项 | 说明 |
|---|---|
| `manifest.ssra 路径` | 可选。缺省时处理「当前目录下的 manifest.ssra」 |
| `--out PATH` | 输出到指定文件（默认原地写回） |
| `--no-backup` | 不自动备份 |
| `--dry-run` | 只统计、不写文件 |
| `-q, --quiet` | 不逐条打印 |

## 版本更新后的流程

1. 让 WeGame 正常更新完（会重下新的 `manifest.ssra` 和 `chunks/*.ssrc`）。
2. 重新运行一次脚本 / exe（自动备份，带时间戳）。
3. 检查 `appdata/prod/localization.txt`：国服为 `resurl=czn.cdn.net.cn/`，
   反和谐需删掉 `.cn` 变成 `resurl=czn.cdn.net/`（本工具不处理该文件，需手动确认）。

## 回滚

脚本写回前会自动在源文件旁生成 `manifest.ssra.bak.<时间戳>` 备份，用备份覆盖
`manifest.ssra` 即可还原。

## 构建 exe

```bash
pip install pyinstaller
pyinstaller --onefile --name reapply_czn reapply_czn.py
# 产物在 dist/reapply_czn.exe
```
