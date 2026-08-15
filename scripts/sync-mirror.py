#!/usr/bin/env python3
"""
sync-mirror.py —— 按 rules/mirror/MANIFEST.txt 同步上游社区规则到本仓库镜像。

用法：在仓库根目录执行  python scripts/sync-mirror.py
（走系统代理：设置环境变量 HTTPS_PROXY=http://127.0.0.1:7890 后再执行）

行为：
- 逐条下载 MANIFEST 里的上游 URL
- 在文件头部写入上游地址、上游仓库、同步时间（供人和 agent 追溯）
- 下载失败/内容异常（过小）时保留旧文件并报错，绝不用坏数据覆盖好数据
- 结束时打印每个文件的规则行数变化
- 同步成功后重建派生表 rules/ai-extra.list（合并 AI 三表、剔除 IP-ASN）
"""
import os, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIRROR = os.path.join(ROOT, "rules", "mirror")
MANIFEST = os.path.join(MIRROR, "MANIFEST.txt")
MIN_BYTES = 50  # 下载结果小于此值视为异常

# ai-extra.list 的来源表与产物路径。
# 为什么需要这张派生表：这三张镜像表合计带 6 条 IP-ASN 规则，而 mihomo 只要
# 遇到任意一条 IP-ASN 就会加载 ASN mmdb（约 9MB）——低配软路由背不起，且
# base 改用 mrs 规则集后已不再声明 geox-url.asn，缺库会回落 GitHub releases
# 直连（启动时代理未起、国内 TLS 超时）。故合并三表、剔除 IP-ASN 行，域名与
# IP-CIDR 一条不丢。被剔的 6 条在 fake-ip + sniffer 环境下几乎从不命中
# （均带 no-resolve，连接始终携带域名），其中 14061/20473 还是 DigitalOcean
# 与 Vultr 的通用 VPS ASN，命中即误判为 AI 服务。
AI_EXTRA_SOURCES = ("AI-VPSDance.list", "Copilot.list", "OpenAI.list")
AI_EXTRA_OUT = os.path.join(ROOT, "rules", "ai-extra.list")

def rule_lines(text):
    return sum(1 for l in text.splitlines() if l.strip() and not l.strip().startswith(("#", ";", "//")))

KNOWN_TYPES = ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "DOMAIN-REGEX", "IP-CIDR", "IP-CIDR6",
               "PROCESS-NAME", "DST-PORT", "SRC-PORT", "GEOIP", "IP-ASN", "SRC-IP-CIDR")

def payload_to_classical(text):
    """自动把 rule-provider 的 payload YAML（如 Loyalsoldier/clash-rules）转成 classical 文本。
    已是 classical 的文件原样返回。"""
    sig = next((l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")), "")
    if sig != "payload:":
        return text, False
    out = []
    for l in text.splitlines():
        s = l.strip()
        if s.startswith("#"):
            out.append(s)
            continue
        if not s.startswith("- "):
            continue
        v = s[2:].strip().strip("'\"")
        v = v.split(" #", 1)[0].split("\t#", 1)[0].strip()   # 去掉行内注释
        import re as _re2
        v = _re2.sub(r"\s*,\s*", ",", v)                      # 规范逗号两侧空格
        head = v.split(",", 1)[0]
        if head in KNOWN_TYPES:
            out.append(v)                                   # payload 里已是 classical 规则
        elif v.startswith("+.") or v.startswith("*."):
            out.append("DOMAIN-SUFFIX," + v[2:])            # 域名通配 → 后缀
        elif "/" in v and (":" in v or v.count(".") == 3):
            out.append(("IP-CIDR6," if ":" in v else "IP-CIDR,") + v + ",no-resolve")
        else:
            out.append("DOMAIN," + v)                       # 裸域名 → 精确匹配
    return "\n".join(out) + "\n", True

def normalize_classical(text):
    """规范化 classical 规则，修复上游常见毛病：
    - IP-CIDR6 裸 IPv6 地址补 /128、IP-CIDR 裸 IPv4 补 /32（mihomo 会拒绝无前缀写法）
    - IP 类规则（IP-CIDR/IP-CIDR6/IP-ASN/GEOIP）缺 no-resolve 时补齐：
      少了它 mihomo 会为匹配规则先做一次本地 DNS 解析，在规则模式下这次解析
      会落到国内 DNS 上 —— 属于 DNS 泄露。上游 payload 常漏写（例：Accademia
      的 Grok_No_Resolve.yaml 里 `IP-CIDR , 17.253.4.125` 就没带）。
      SRC-IP-CIDR 不在此列：源 IP 无需解析，加 no-resolve 无意义。
    - DOMAIN / DOMAIN-SUFFIX 里含 `*` 通配的行改写成注释：
      这两种类型【不支持】通配符，mihomo 加载时会报错并跳过该条。
      上游实例：ACL4SSR 的 UnBan.list 有 `DOMAIN-SUFFIX,*.tokenplus.app`。
      正确写法本应是 `DOMAIN-SUFFIX,tokenplus.app`（后缀匹配天然覆盖所有子域），
      但这里【不】替我们猜上游意图、直接改成有效规则 —— 那等于擅自扩大匹配面。
      改为注释保留原文，既消掉内核报错，又留下痕迹供日后核对上游是否修正。
    对注释和其它规则类型原样保留。"""
    NO_RESOLVE_TYPES = ("IP-CIDR", "IP-CIDR6", "IP-ASN", "GEOIP")
    WILDCARD_BAD_TYPES = ("DOMAIN", "DOMAIN-SUFFIX")
    out = []
    for l in text.splitlines():
        st = l.strip()
        if not st or st.startswith(("#", ";", "//")):
            out.append(l.rstrip())
            continue
        parts = [p.strip() for p in st.split(",")]
        if parts[0] in WILDCARD_BAD_TYPES and len(parts) >= 2 and "*" in parts[1]:
            out.append("# [sync-mirror] 已停用：%s 不支持通配符，原文 -> %s" % (parts[0], st))
            continue
        if parts[0] in ("IP-CIDR6", "IP-CIDR") and len(parts) >= 2 and "/" not in parts[1]:
            parts[1] += "/128" if parts[0] == "IP-CIDR6" else "/32"
        if parts[0] in NO_RESOLVE_TYPES and "no-resolve" not in parts[1:]:
            parts.append("no-resolve")
        out.append(",".join(parts))
    return "\n".join(out) + "\n"

def build_ai_extra():
    """合并 AI_EXTRA_SOURCES 三张镜像表为 rules/ai-extra.list，剔除 IP-ASN 行。
    在镜像同步之后执行，让产物始终跟随最新镜像内容。
    去重按「规则全文」判定：三表之间存在重复条目（例如 OpenAI 与 Copilot 都带
    24.199.123.28/32），保留首次出现的位置以维持上游内的语义顺序。
    返回 (规则条数, 剔除的 IP-ASN 条数)；来源表缺失时抛异常由调用方处理。"""
    seen = set()
    body = []
    dropped = []
    for name in AI_EXTRA_SOURCES:
        src = os.path.join(MIRROR, name)
        if not os.path.exists(src):
            raise FileNotFoundError(f"缺少来源表 {name}，请先完成镜像同步")
        body.append(f"\n# ---------- from mirror/{name} ----------")
        for line in open(src, encoding="utf-8").read().splitlines():
            st = line.strip()
            if not st or st.startswith(("#", ";", "//")):
                continue
            if st.split(",", 1)[0].strip().upper() == "IP-ASN":
                dropped.append(f"{name}: {st}")
                continue
            if st in seen:
                continue
            seen.add(st)
            body.append(st)

    header = (
        "# ===== DERIVED RULE (auto-generated, do not edit by hand) =====\n"
        "# ai-extra.list —— AI 服务补充规则（合并镜像表、剔除 IP-ASN）\n"
        "# 绑定分组: 🤖 AI 服务（openclash*.ini）/ 🚀 遵纪守法小组（basic.ini）\n"
        "#\n"
        f"# Sources: {', '.join('mirror/' + n for n in AI_EXTRA_SOURCES)}\n"
        f"# Generated: {time.strftime('%Y-%m-%d %H:%M:%S %z')}\n"
        "# Generator: python scripts/sync-mirror.py  (镜像同步后自动重建)\n"
        "#\n"
        "# 为什么剔除 IP-ASN：mihomo 只要遇到任意一条 IP-ASN 就会加载 ASN mmdb\n"
        "# （约 9MB）。本仓库 base 已改用 mrs 规则集、不再声明 geox-url.asn，\n"
        "# 缺库会回落 GitHub releases 直连（启动时代理未起、国内 TLS 超时）。\n"
        "# 被剔条目均带 no-resolve，在 fake-ip + sniffer 下连接始终携带域名，\n"
        "# 几乎从不命中；其中 14061/20473 是 DigitalOcean 与 Vultr 的通用 VPS\n"
        "# ASN，命中反而把无关站点误判为 AI 服务。域名与 IP-CIDR 一条不丢。\n"
        f"# Dropped IP-ASN: {len(dropped)} 条\n"
        + "".join(f"#   - {d}\n" for d in dropped) +
        "# ==============================================================\n"
    )
    open(AI_EXTRA_OUT, "w", encoding="utf-8", newline="\n").write(
        header + "\n".join(body).lstrip("\n") + "\n")
    return len(seen), len(dropped)

def main():
    entries = []
    for line in open(MANIFEST, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, url = line.split("\t") if "\t" in line else line.split(None, 1)
        entries.append((name.strip(), url.strip()))
    print(f"manifest: {len(entries)} 个镜像目标\n")

    failed = []
    for name, url in entries:
        dst = os.path.join(MIRROR, name)
        old = open(dst, encoding="utf-8").read() if os.path.exists(dst) else ""
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "sync-mirror/1.0"})
            body = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
            if len(body) < MIN_BYTES:
                raise ValueError(f"内容过小({len(body)}B)，疑似异常响应")
        except Exception as e:
            print(f"  ✗ {name}: 下载失败，保留旧文件 —— {e}")
            failed.append(name)
            continue
        body, converted = payload_to_classical(body)
        body = normalize_classical(body)
        import re as _re
        m = _re.search(r"githubusercontent\.com/([^/]+/[^/]+)/", url)
        repo = m.group(1) if m else "unknown"
        header = (
            "# ===== MIRRORED RULE (auto-generated header) =====\n"
            f"# Upstream: {url}\n"
            f"# Upstream repo: {repo}\n"
            f"# Synced: {time.strftime('%Y-%m-%d %H:%M:%S %z')}\n"
            + ("# Converted: payload YAML -> classical (by sync-mirror)\n" if converted else "")
            + "# Update: python scripts/sync-mirror.py  (或让 Claude/agent 执行)\n"
            "# =================================================\n"
        )
        open(dst, "w", encoding="utf-8", newline="\n").write(header + body)
        print(f"  ✓ {name}: {rule_lines(old)} -> {rule_lines(body)} 条规则")

    print(f"\n完成：{len(entries)-len(failed)} 成功，{len(failed)} 失败")
    if failed:
        print("失败列表:", ", ".join(failed))
        sys.exit(1)

    # 镜像同步成功后重建派生表（放在失败退出之后：来源表未刷新时不生成半新半旧的产物）
    try:
        kept, dropped = build_ai_extra()
        print(f"\n派生：rules/ai-extra.list  {kept} 条规则（剔除 IP-ASN {dropped} 条）")
    except Exception as e:
        print(f"\n✗ 生成 rules/ai-extra.list 失败：{e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
