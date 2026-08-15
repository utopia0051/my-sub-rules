#!/usr/bin/env python3
"""
check-encoding.py —— 提交前自检：编码、行尾、分组名引用完整性。

用法：在仓库根目录执行  python scripts/check-encoding.py
（Windows 上若要看中文报告，先设 $env:PYTHONUTF8="1"；本脚本报告体为 ASCII，
  不设也不会崩。）

为什么需要它：本仓库的 config/*.ini 里大量使用中文与 emoji 分组名
（如 `\U0001F30D 国外网站`）。这些字符一旦在编辑过程中被 shell 转码破坏，
`ruleset=` 引用的分组名就对不上 `custom_proxy_group=` 定义的名字，
subconverter 不会报错，只会静默产出一份分流全错的配置。
行尾同理：混合 CRLF/LF 会让 diff 变成整文件重写，掩盖真实改动。

检查项：
  1. 文件是合法 UTF-8。除 .ps1 外不得带 BOM；.ps1 必须带 BOM
     （Windows PowerShell 5.1 读无 BOM 的 UTF-8 脚本会按 ANSI 解码，
      脚本里的中文注释与字符串会直接乱码，所以这里是反过来要求的）
  2. 不含 U+FFFD 替换字符
  3. 不含连续问号（cp936/cp1252 转码损坏的典型痕迹）
  4. 行尾全为 LF，且文件以换行结尾
  5. 每条 ruleset= 的分组名，都能在同一文件的 custom_proxy_group= 里找到
     （DIRECT / REJECT / REJECT-DROP / GLOBAL / PASS 等内置策略除外）
  6. 每条 ruleset= 引用的本仓库 rules/ 路径，文件确实存在
退出码：有问题返回 1，全绿返回 0。
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR = os.path.join(ROOT, "config")
RULES_DIR = os.path.join(ROOT, "rules")
BASE_DIR = os.path.join(ROOT, "base")

# subconverter / mihomo 的内置策略，出现在 ruleset= 的分组位置上是合法的
BUILTIN_POLICIES = {
    "DIRECT", "REJECT", "REJECT-DROP", "REJECT-TINYGIF",
    "GLOBAL", "PASS", "COMPATIBLE",
}

SKIP_DIRS = {".git", "_tmp", "__pycache__", "node_modules"}
BINARY_EXT = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".mrs",
              ".dat", ".mmdb", ".zip", ".gz", ".7z"}

# Windows PowerShell 5.1 只有见到 BOM 才会把 .ps1 当 UTF-8 读，否则按系统 ANSI
# 代码页解码，脚本里的中文全废。所以 .ps1 是唯一必须带 BOM 的类型。
BOM_REQUIRED_EXT = {".ps1"}

# 本仓库 raw 链接前缀，用于把 ruleset 的 URL 还原成本地路径
RAW_PREFIX = "https://raw.githubusercontent.com/utopia0051/my-sub-rules/main/"

problems = []


def fail(rel, line_no, msg):
    where = "%s:%d" % (rel, line_no) if line_no else rel
    problems.append("%s: %s" % (where, msg))


def rel_of(path):
    return os.path.relpath(path, ROOT).replace("\\", "/")


def check_text_file(path):
    """返回解码后的文本，顺带记录编码与行尾问题；无法解码则返回 None。"""
    rel = rel_of(path)
    with open(path, "rb") as fh:
        raw = fh.read()
    if not raw:
        return ""

    has_bom = raw.startswith(b"\xef\xbb\xbf")
    wants_bom = os.path.splitext(path)[1].lower() in BOM_REQUIRED_EXT
    if has_bom and not wants_bom:
        fail(rel, 0, "has UTF-8 BOM (must be BOM-less)")
    if wants_bom and not has_bom:
        fail(rel, 0, "missing UTF-8 BOM (PowerShell 5.1 would decode it as ANSI)")
    if has_bom:
        raw = raw[3:]

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        fail(rel, 0, "not valid UTF-8 at byte offset %d" % exc.start)
        return None

    # 行尾：只允许 LF
    parts = raw.split(b"\n")
    crlf = sum(1 for p in parts[:-1] if p.endswith(b"\r"))
    if crlf:
        lf = len(parts) - 1 - crlf
        kind = "MIXED (crlf=%d, lf=%d)" % (crlf, lf) if lf else "all CRLF (%d)" % crlf
        fail(rel, 0, "line endings %s -- repo is LF-only" % kind)
    if not raw.endswith(b"\n"):
        fail(rel, 0, "missing trailing newline")

    for n, line in enumerate(text.splitlines(), 1):
        if "\ufffd" in line:
            fail(rel, n, "U+FFFD replacement char -> %s" % line.strip()[:80])
        # 判断前先剔掉两类合法出现的 ?：URL 查询串，以及反引号包住的行内代码
        # （README 里讲“搜连续 `???`”这类说明文字，本身就含连续问号）
        probe = re.sub(r"`[^`]*`", "", re.sub(r"https?://\S+", "", line))
        if re.search(r"\?{2,}", probe):
            fail(rel, n, "consecutive '?' (transcoding damage?) -> %s" % line.strip()[:80])
    return text


def check_ini(path, text):
    rel = rel_of(path)
    defined = set()
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("custom_proxy_group="):
            defined.add(s[len("custom_proxy_group="):].split("`", 1)[0].strip())

    rulesets = 0
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s.startswith("ruleset="):
            continue
        rulesets += 1
        body = s[len("ruleset="):]
        group, _, target = body.partition(",")
        group = group.strip()
        target = target.strip()
        if group not in defined and group not in BUILTIN_POLICIES:
            fail(rel, n, "ruleset group %r is neither defined nor builtin" % group)
        if target.startswith(RAW_PREFIX):
            local = os.path.join(ROOT, target[len(RAW_PREFIX):].replace("/", os.sep))
            if not os.path.isfile(local):
                fail(rel, n, "referenced list missing in repo -> %s" % target[len(RAW_PREFIX):])
    return len(defined), rulesets


def rule_count(text):
    return sum(1 for l in text.splitlines()
               if l.strip() and not l.strip().startswith("#"))


def main():
    print("== config/*.ini ==")
    for name in sorted(os.listdir(CONFIG_DIR)):
        if not name.endswith(".ini"):
            continue
        path = os.path.join(CONFIG_DIR, name)
        text = check_text_file(path)
        if text is None:
            continue
        groups, rulesets = check_ini(path, text)
        print("  %-24s groups=%-3d ruleset=%-3d" % (name, groups, rulesets))

    print("== rules/*.list ==")
    for name in sorted(os.listdir(RULES_DIR)):
        path = os.path.join(RULES_DIR, name)
        if not os.path.isfile(path):
            continue
        text = check_text_file(path)
        if text is None:
            continue
        print("  %-24s rules=%d" % (name, rule_count(text)))

    print("== rules/mirror + base + scripts + docs ==")
    checked = 0
    for root, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        if os.path.abspath(root) in (CONFIG_DIR, RULES_DIR):
            continue
        for name in filenames:
            if os.path.splitext(name)[1].lower() in BINARY_EXT:
                continue
            path = os.path.join(root, name)
            with open(path, "rb") as fh:
                head = fh.read(4096)
            if b"\x00" in head:
                continue
            check_text_file(path)
            checked += 1
    print("  scanned %d additional text files" % checked)

    print("")
    if problems:
        print("PROBLEMS: %d" % len(problems))
        for p in problems:
            sys.stdout.write("  " + p.encode("ascii", "replace").decode("ascii") + "\n")
        return 1
    print("PROBLEMS: 0  (encoding / line endings / group refs all clean)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
