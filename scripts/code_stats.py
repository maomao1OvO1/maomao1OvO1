#!/usr/bin/env python3
# 统计 GitHub 公开仓库的代码总量，写出 code-stats.json 与 code-stats.svg。
#
# 调用方：.github/workflows/code-stats.yml 每天 UTC 21:00 运行，或在仓库根目录手动执行
#         python3 scripts/code_stats.py。
# 依赖：Python 3 标准库；GitHub REST API（/users/{OWNER}/repos 与各仓库的 languages_url）。
# 环境变量：OWNER 覆盖默认账号名；GH_TOKEN 或 GITHUB_TOKEN 可选，提供后 GitHub API 限额更高。
# 主流程：分页拉取公开仓库列表 -> 跳过 fork -> 逐个读取 GitHub linguist 统计的字节数
#         -> 汇总 -> 在当前工作目录写出 code-stats.json 与 code-stats.svg。
# 注意：两个输出文件由本脚本生成，不手改；写文件用相对路径，必须在仓库根目录执行。
#       统计只覆盖公开仓库（public），不含私有仓库；fork 记入 excluded_forks 且不计入总量。
import datetime
import json
import os
import sys
import urllib.request

# OWNER 未设置或为空时回退到默认账号名，用来拼出 /users/{OWNER}/repos 查询地址。
# 令牌只从环境变量读取，不写进文件或日志；匿名请求限额低，提供令牌后限额更高。
OWNER = os.environ.get("OWNER") or "maomao1OvO1"
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""

# 深色主题配色：深紫底、卡片底和两级文字颜色供整张图共用。
# C_BAR 共 8 个强调色，仓库条形与语言图例按索引循环取色；增删颜色会改变各条目的配色对应关系。
C_BG = "#2D1B4E"       # 深紫底
C_CARD = "#3B2A5E"     # 卡片底
C_TEXT = "#F5F3FF"     # 主文字
C_DIM = "#C4B5FD"      # 次要文字
C_BAR = ["#9F7AEA", "#68D391", "#FF6EC7", "#4FD1C5", "#FFD93D", "#F6AD55", "#63B3ED", "#FC8181"]


def api(url):
    """带认证地 GET 一个 GitHub API（本地跑没 token 也能用，只是限额低）"""
    # 参数 url：完整的 GitHub REST API 地址。
    # 返回：响应体 JSON 解析后的 dict 或 list。
    # 副作用：发出一次 HTTPS GET 请求；限额用尽、网络故障等会抛出异常，由调用方决定是否跳过。
    # User-Agent 是 GitHub API 必填请求头；Accept 固定为当前 REST API 版本；超时 30 秒避免任务卡死。
    headers = {"User-Agent": "code-stats", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def human(n):
    """把字节数变好看：9493842 → 9.05 MiB"""
    # 参数 n：字节数（非负整数）；返回：带单位的格式化字符串，B 不带小数，其余保留 2 位。
    # 按 1024 进制换算（1 KiB = 1024 B），最大到 GiB；这是二进制单位，不是十进制 GB。
    for unit in ("B", "KiB", "MiB", "GiB"):
        if n < 1024 or unit == "GiB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.2f} {unit}"
        n /= 1024


def esc(s):
    """SVG 里出现的文本必须转义，否则 & < > 会把标签搞坏"""
    # 参数 s：写入 SVG 文本节点的内容，先转成字符串；返回：转义 & < > 之后的文本。
    # 只用于文本节点，不用于属性值，因此没有转义引号；若改用于属性，需要另行转义引号。
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render_svg(stats):
    """把统计结果画成一张总览图：左边是各仓库条形，右边是语言占比"""
    # 参数 stats：与 main 写出的 JSON 同一套字段；返回：完整的 SVG 文本，不写文件（写盘在 main 里）。
    # 依赖颜色常量 C_*；改动版面常量、字号或新增一行文字后，要重新生成 code-stats.svg 核对是否溢出。
    repos = stats["repos"][:8]                     # 最多画前 8 个仓库（已按字节数降序），更多明细只留在 JSON 里
    langs = list(stats["languages"].items())[:6]   # 语言最多列前 6 种（已按字节数降序），占比分母只按这 6 种算
    top = max((r["bytes"] for r in repos), default=1)  # 归一化基准；default=1 同时防 repos 为空时报错和除零

    W = 900               # 画布宽度（像素）
    head_h = 118          # 头部高度：标题 + 总字节数 + 口径说明
    row_h = 30            # 每个仓库占用的行高
    body_h = len(repos) * row_h + 16   # 仓库条形区高度，随仓库数量变化
    lang_h = 96           # 底部语言占比区高度：占比条 + 图例
    H = head_h + body_h + lang_h       # 画布总高度，viewBox 与 height 共用

    s = []
    s.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
             f'viewBox="0 0 {W} {H}" font-family="-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif">')
    # 背景 + 圆角
    s.append(f'<rect x="0" y="0" width="{W}" height="{H}" rx="16" fill="{C_BG}"/>')
    # 顶部：标题 + 大数字 + 副信息
    s.append(f'<text x="28" y="36" fill="{C_DIM}" font-size="15">毛毛的代码总览</text>')
    s.append(f'<text x="28" y="80" fill="{C_TEXT}" font-size="34" font-weight="bold">{esc(stats["human"])}</text>')
    s.append(f'<text x="28" y="104" fill="{C_DIM}" font-size="13">'
             f'所有仓库代码总量 · 共 {stats["repo_count"]} 个仓库（已排除 fork） · 更新于 {esc(stats["updated"])}</text>')

    # 中部：各仓库条形。左侧 28px 边距放仓库名（固定宽 name_w），中间是条形轨道，右侧 130px 留给字节数文字。
    # 条长按最大仓库的字节数等比缩放；top 为 0 时比例为 0。
    y = head_h
    name_w = 250
    bar_w = W - 28 - name_w - 130
    for i, r in enumerate(repos):
        ratio = (r["bytes"] / top) if top else 0
        w = max(4, int(bar_w * ratio))             # 至少给 4px，否则小仓库看不见
        color = C_BAR[i % len(C_BAR)]
        s.append(f'<text x="28" y="{y + 19}" fill="{C_TEXT}" font-size="13">{esc(r["name"])}</text>')
        s.append(f'<rect x="{28 + name_w}" y="{y + 6}" width="{bar_w}" height="16" rx="8" fill="{C_CARD}"/>')
        s.append(f'<rect x="{28 + name_w}" y="{y + 6}" width="{w}" height="16" rx="8" fill="{color}"/>')
        s.append(f'<text x="{28 + name_w + bar_w + 12}" y="{y + 19}" fill="{C_DIM}" font-size="12">{esc(r["human"])}</text>')
        y += row_h

    # 底部：语言占比（一条堆叠条 + 图例）。各段宽度按前 6 种语言的字节数之和分配，
    # 不是全部语言的占比；total 加 or 1 防止没有任何语言时除以零。
    y = head_h + body_h
    s.append(f'<text x="28" y="{y + 14}" fill="{C_DIM}" font-size="13">语言占比</text>')
    bar_y = y + 24
    total = sum(v for _, v in langs) or 1
    x = 28
    stack_w = W - 56
    for i, (name, v) in enumerate(langs):
        w = max(2, int(stack_w * v / total))       # 最小 2px，避免占比很小的语言看不见
        if i == len(langs) - 1:
            w = max(2, W - 28 - x)                 # 最后一段补齐，避免累计误差留缝
        s.append(f'<rect x="{x}" y="{bar_y}" width="{w}" height="18" rx="6" fill="{C_BAR[i % len(C_BAR)]}"/>')
        x += w
    # 图例：每个条目占 150px，圆点与文字颜色对应上面的色段；lx 超过 W - 160 时换到下一行（行距 22px）。
    # 当前最多 6 种语言会排成两行，lang_h 是按这个高度预留的，增删条目或改字号时要同步调整。
    lx, ly = 28, bar_y + 42
    for i, (name, v) in enumerate(langs):
        pct = v / total * 100
        s.append(f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{C_BAR[i % len(C_BAR)]}"/>')
        s.append(f'<text x="{lx + 16}" y="{ly}" fill="{C_DIM}" font-size="12">'
                 f'{esc(name)} {pct:.1f}%</text>')
        lx += 150
        if lx > W - 160:
            lx, ly = 28, ly + 22
    s.append('</svg>')
    return "\n".join(s)


def main():
    # 主流程：分页拉取公开仓库 -> 排除 fork -> 逐仓读取语言字节数 -> 汇总并写出两个产物。
    # 无参数、无返回值；副作用：调用 GitHub API、向标准输出打印汇总、向标准错误打印被跳过的仓库、
    # 在当前工作目录覆盖写入 code-stats.json 与 code-stats.svg。运行前切到仓库根目录或期望的输出目录。
    repos, page = [], 1
    # /users/{OWNER}/repos 每页最多 100 条，page 从 1 递增，返回空列表时结束。
    # 该接口只列公开仓库（public repositories），私有仓库不在统计范围内；type=owner 限定为 OWNER 名下的仓库。
    while True:
        batch = api(
            f"https://api.github.com/users/{OWNER}/repos"
            f"?per_page=100&page={page}&type=owner"
        )
        if not batch:
            break
        repos += batch
        page += 1

    total, langs, per_repo, skipped = 0, {}, [], []
    # total：所有统计仓库的字节数合计；langs：各语言累计字节数；per_repo：每仓一条明细；skipped：被排除的 fork 仓库名。
    for r in repos:
        if r.get("fork"):  # fork 是上游项目的代码，不计入统计，只记下仓库名供核对
            skipped.append(r["name"])
            continue
        # languages_url 是仓库对象自带的接口地址；返回 {语言名: 字节数}，由 GitHub 用 linguist 识别统计。
        try:
            d = api(r["languages_url"])  # 该仓库各语言的字节数
        except Exception as e:  # 单个仓库失败（限额、超时、404 等）不影响整体，只在标准错误告警
            print(f"  跳过 {r['name']}：{e}", file=sys.stderr)
            continue
        # 仓库总字节数取各语言之和；同一份响应同时累计到 total、langs 和 per_repo，保证三处口径一致。
        s = sum(d.values())
        total += s
        per_repo.append({"name": r["name"], "bytes": s, "human": human(s)})
        for k, v in d.items():
            langs[k] = langs.get(k, 0) + v

    # 输出结构固定：bytes 为总字节数（机器读），human 为格式化总量（README 的徽章读这个字段），
    # repos 与 languages 均按字节数从大到小排序；repo_count 是实际参与统计的仓库数（不含 fork 和请求失败的仓库）；
    # excluded_forks 列出被跳过的 fork；updated 是 UTC 时间字符串，每次运行都会变化。
    out = {
        "bytes": total,                                          # 机器读这个
        "human": human(total),                                   # 徽章显示这个
        "repos": sorted(per_repo, key=lambda x: -x["bytes"]),     # 各仓库明细
        "languages": dict(sorted(langs.items(), key=lambda x: -x[1])),
        "repo_count": len(per_repo),
        "excluded_forks": skipped,
        "updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }
    # 输出路径相对当前工作目录：工作流在仓库根目录运行，文件因此落在仓库根目录。
    # utf-8 + ensure_ascii=False 让中文原样写出，indent=2 让 JSON 的每次差异便于 diff。
    with open("code-stats.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    with open("code-stats.svg", "w", encoding="utf-8") as f:
        f.write(render_svg(out))

    # 在标准输出打印一行汇总，便于在 Actions 日志里核对统计数量和总字节数。
    print(f"✅ 合计 {out['human']}（{total} 字节）· 统计 {out['repo_count']} 个仓库"
          f" · 排除 fork {len(skipped)} 个 · 已生成 code-stats.json 与 code-stats.svg")


# 直接执行脚本（或由工作流调用）时运行 main；被其他模块 import 时只暴露函数，不发请求、不写文件。
if __name__ == "__main__":
    main()
