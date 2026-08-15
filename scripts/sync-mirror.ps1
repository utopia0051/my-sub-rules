# sync-mirror.ps1 —— Windows 一键同步上游社区规则到本仓库镜像
# 用法：在仓库根目录右键"使用 PowerShell 运行"，或：
#   powershell -ExecutionPolicy Bypass -File scripts\sync-mirror.ps1
# 需要走代理时先执行：$env:HTTPS_PROXY = "http://127.0.0.1:7890"

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Mirror = Join-Path $Root "rules\mirror"
$Manifest = Join-Path $Mirror "MANIFEST.txt"
$MinBytes = 50

# ai-extra.list 的来源表与产物路径（逻辑与 sync-mirror.py 的 build_ai_extra 一致）。
# 这三张镜像表合计带 6 条 IP-ASN，而 mihomo 只要遇到任意一条 IP-ASN 就会加载
# ASN mmdb（约 9MB）；base 已改用 mrs 规则集、不再声明 geox-url.asn，缺库会
# 回落 GitHub releases 直连（启动时代理未起、国内 TLS 超时）。故合并三表、
# 剔除 IP-ASN 行，域名与 IP-CIDR 一条不丢。
$AiExtraSources = @('AI-VPSDance.list', 'Copilot.list', 'OpenAI.list')
$AiExtraOut = Join-Path $Root "rules\ai-extra.list"

$ok = 0; $fail = @()
Get-Content $Manifest -Encoding UTF8 | ForEach-Object {
    $line = $_.Trim()
    if (-not $line -or $line.StartsWith("#")) { return }
    $parts = $line -split "`t| +", 2
    $name = $parts[0].Trim(); $url = $parts[1].Trim()
    $dst = Join-Path $Mirror $name
    try {
        $body = (Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 60).Content
        if ($body.Length -lt $MinBytes) { throw "内容过小($($body.Length)B)" }
        # payload YAML -> classical 自动转换（如 Loyalsoldier/clash-rules）
        $converted = $false
        $sig = ($body -split "`n" | Where-Object { $_.Trim() -and -not $_.Trim().StartsWith('#') } | Select-Object -First 1).Trim()
        if ($sig -eq 'payload:') {
            $known = @('DOMAIN','DOMAIN-SUFFIX','DOMAIN-KEYWORD','DOMAIN-REGEX','IP-CIDR','IP-CIDR6','PROCESS-NAME','DST-PORT','SRC-PORT','GEOIP','IP-ASN','SRC-IP-CIDR')
            $out = foreach ($l in ($body -split "`n")) {
                $s = $l.Trim()
                if ($s.StartsWith('#')) { $s; continue }
                if (-not $s.StartsWith('- ')) { continue }
                $v = $s.Substring(2).Trim().Trim("'").Trim('"')
                $v = ($v -split ' #', 2)[0].Trim()
                $v = $v -replace '\s*,\s*', ','
                $head = ($v -split ',', 2)[0]
                if ($known -contains $head) { $v }
                elseif ($v.StartsWith('+.') -or $v.StartsWith('*.')) { "DOMAIN-SUFFIX," + $v.Substring(2) }
                elseif ($v.Contains('/') -and ($v.Contains(':') -or ([regex]::Matches($v, '\.')).Count -eq 3)) {
                    $(if ($v.Contains(':')) { "IP-CIDR6,$v,no-resolve" } else { "IP-CIDR,$v,no-resolve" })
                }
                else { "DOMAIN,$v" }
            }
            $body = ($out -join "`n") + "`n"
            $converted = $true
        }
        # 规范化：裸 IP-CIDR/IP-CIDR6 补前缀（mihomo 拒绝无前缀），IP 类规则补
        # no-resolve（缺了会触发本地 DNS 解析 = 规则模式下泄露，上游 payload 常漏写）。
        # SRC-IP-CIDR 不在此列：源 IP 无需解析。逻辑与 sync-mirror.py 保持一致。
        $noResolve = @('IP-CIDR','IP-CIDR6','IP-ASN','GEOIP')
        $norm = foreach ($l in ($body -split "`n")) {
            $st = $l.Trim()
            if (-not $st -or $st -match '^(#|;|//)') { $l.TrimEnd(); continue }
            $p = @(($st -split ',').Trim())
            if ($p[0] -in 'IP-CIDR','IP-CIDR6' -and $p.Count -ge 2 -and $p[1] -notmatch '/') {
                $p[1] += if ($p[0] -eq 'IP-CIDR6') { '/128' } else { '/32' }
            }
            if ($p[0] -in $noResolve -and $p -notcontains 'no-resolve') { $p += 'no-resolve' }
            $p -join ','
        }
        # py 的 splitlines() 丢弃尾部空元素，-join 不会 —— TrimEnd 对齐两者产出
        $body = ($norm -join "`n").TrimEnd("`n") + "`n"
        $stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz"
        $repo = if ($url -match 'githubusercontent\.com/([^/]+/[^/]+)/') { $Matches[1] } else { 'unknown' }
        $conv = if ($converted) { "# Converted: payload YAML -> classical (by sync-mirror)`n" } else { "" }
        $header = "# ===== MIRRORED RULE (auto-generated header) =====`n# Upstream: $url`n# Upstream repo: $repo`n# Synced: $stamp`n$conv# Update: python scripts/sync-mirror.py  (或让 Claude/agent 执行)`n# =================================================`n"
        [System.IO.File]::WriteAllText($dst, $header + $body, (New-Object System.Text.UTF8Encoding($false)))
        $lines = ($body -split "`n" | Where-Object { $_.Trim() -and -not $_.Trim().StartsWith("#") }).Count
        Write-Host "  OK  $name  ($lines 条规则)"
        $script:ok++
    } catch {
        Write-Host "  FAIL $name  保留旧文件 —— $_" -ForegroundColor Red
        $script:fail += $name
    }
}
Write-Host "`n完成：$ok 成功，$($fail.Count) 失败"
if ($fail.Count -gt 0) { Write-Host ("失败列表: " + ($fail -join ", ")) -ForegroundColor Red; exit 1 }

# 镜像同步成功后重建派生表（放在失败退出之后：来源表未刷新时不生成半新半旧的产物）
$seen = [System.Collections.Generic.HashSet[string]]::new()
$body = [System.Collections.Generic.List[string]]::new()
$dropped = [System.Collections.Generic.List[string]]::new()
foreach ($name in $AiExtraSources) {
    $src = Join-Path $Mirror $name
    if (-not (Test-Path -LiteralPath $src)) {
        Write-Host "`nFAIL 生成 rules\ai-extra.list：缺少来源表 $name" -ForegroundColor Red
        exit 1
    }
    $body.Add("`n# ---------- from mirror/$name ----------")
    foreach ($l in (Get-Content -LiteralPath $src -Encoding UTF8)) {
        $st = $l.Trim()
        if (-not $st -or $st -match '^(#|;|//)') { continue }
        if (($st -split ',', 2)[0].Trim().ToUpper() -eq 'IP-ASN') { $dropped.Add("${name}: $st"); continue }
        if (-not $seen.Add($st)) { continue }
        $body.Add($st)
    }
}
$stamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz"
$dropLines = ($dropped | ForEach-Object { "#   - $_`n" }) -join ''
$header = @"
# ===== DERIVED RULE (auto-generated, do not edit by hand) =====
# ai-extra.list —— AI 服务补充规则（合并镜像表、剔除 IP-ASN）
# 绑定分组: 🤖 AI 服务（openclash*.ini）/ 🚀 遵纪守法小组（basic.ini）
#
# Sources: $(($AiExtraSources | ForEach-Object { "mirror/$_" }) -join ', ')
# Generated: $stamp
# Generator: python scripts/sync-mirror.py  (镜像同步后自动重建)
#
# 为什么剔除 IP-ASN：mihomo 只要遇到任意一条 IP-ASN 就会加载 ASN mmdb
# （约 9MB）。本仓库 base 已改用 mrs 规则集、不再声明 geox-url.asn，
# 缺库会回落 GitHub releases 直连（启动时代理未起、国内 TLS 超时）。
# 被剔条目均带 no-resolve，在 fake-ip + sniffer 下连接始终携带域名，
# 几乎从不命中；其中 14061/20473 是 DigitalOcean 与 Vultr 的通用 VPS
# ASN，命中反而把无关站点误判为 AI 服务。域名与 IP-CIDR 一条不丢。
# Dropped IP-ASN: $($dropped.Count) 条
$dropLines# ==============================================================

"@
$text = $header + (($body -join "`n").TrimStart("`n")) + "`n"
[System.IO.File]::WriteAllText($AiExtraOut, $text, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "`n派生：rules\ai-extra.list  $($seen.Count) 条规则（剔除 IP-ASN $($dropped.Count) 条）"
