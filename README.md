# my-sub-rules —— 订阅转换分流规则（机场/自建双组 · 防泄露版）

subconverter 远程配置 ×2 + Clash/mihomo 基础模板。相比旧版 [utopia0051/sub-rules](https://github.com/utopia0051/sub-rules) 的核心改进：

1. **规则新鲜且完全自主可控**：旧版把 90+ 个规则快照拷进仓库后三年不更新，分流烂掉——根因是"有副本、无更新机制"。新版采用**带同步机制的镜像**：社区规则（上游 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script)）收在本仓库 `rules/mirror/` 下，每个文件头部记录上游地址和同步时间，`MANIFEST.txt` 是完整来源清单，跑一次 `scripts/sync-mirror.py`（或让 Claude/agent 执行）即可全部刷新。上游删库不受影响，规则也不会再冻死。
2. **防 DNS 泄露**：旧版没有指定 `clash_rule_base`，DNS 吃后端默认模板。新版自带 `base/clash_base.yml`：fake-ip 模式 + 全程加密 DoH + 节点域名专用解析。
3. **防 WebRTC/UDP 泄露**：`🔒 隐私防护` 分组拦截 STUN（域名+端口双重匹配），配合 TUN 模式，WebRTC 检测不再暴露真实 IP。
4. **区分机场与自建节点**：双来源配置按当前机场节点的专属命名标签分到 `✈️ 机场订阅`，其余节点进入 `🚀 遵纪守法小组`；去掉了多余的 `Proxies` 混合组，个人规则已迁移到 `rules/` 下。

## 仓库结构

```
config/sub-rules.ini      Clash 完整版：机场/自建双组 + AI/流媒体/Telegram/广告/隐私分组
config/basic.ini          Clash 精简版：单组直出（对标旧 Basic/basic.ini），同样防泄露
config/shadowrocket.ini   Shadowrocket 专用（iOS）：同分组、STUN 端口内联、DoH 防泄露
config/sub-rules-adblock.ini        【可选/备用】硬核去广告版：= sub-rules.ini + Cats-Team AdRules
config/openclash.ini      软路由精简版：.mrs 规则集替代大表、手动选节点、防泄露完整
config/openclash-jichang.ini  软路由精简版·仅机场订阅：规则同 openclash.ini，只留一个机场节点组（高倍率节点在末尾）
config/openclash-dange.ini    软路由精简版·仅自建节点：规则同 openclash.ini，只留一个自建节点组
base/clash_base.yml       Clash/mihomo 基础模板（DNS 防泄露、sniffer、TUN 参数、rule-providers）
base/shadowrocket.conf    Shadowrocket 基础模板（Surge 格式，DoH + 关 IPv6）
rules/claude-code.list    Claude/Claude Code 完整域名（API/CDN/认证/遥测/IP 段）
rules/chatgpt.list        OpenAI/ChatGPT 完整域名（含 sora/chat.com 等新域名）
rules/ai-misc.list        其他 AI 服务（Perplexity 等，后续新 AI 域名加这里）
rules/ai-extra.list       【派生·勿手改】AI-VPSDance+Copilot+OpenAI 三表合并去重、剔除 IP-ASN
rules/mirror/AI-VPSDance.list  AI 分流聚合（VPSDance，82 个 provider：Cursor/Devin/Midjourney 等）
                          ⚠️ 含 IP-ASN，仅 shadowrocket.ini 直接引用；Clash 侧走 ai-extra.list
rules/leak-test.list      IP/泄露检测站强制走代理（测试时看统一节点 IP）
rules/acg.list            二次元/漫画（Pixiv/Niconico/Bangumi/EH/拷贝漫画等）
rules/finance-proxy.list  港美股券商(富途/华盛)+加密交易所(币安/Gate)走代理
rules/finance-direct.list 境外银行(汇丰/众安)走直连
rules/docker.list         Docker 走代理（拉镜像更稳）
rules/apple-proxy.list    Apple 分区敏感服务（App Store/Apple ID/iCloud）走 🍎 Apple 组（美区 ID）
rules/custom-direct.list  个人直连（已迁移：PT 站、NTP、ddns、路由器、Steam CDN；含抖音 13 条）
rules/douyin-live.list    抖音客户端/直播直连（58 条字节系 CDN，修直播卡顿；仅 6 份主配置引用）
rules/custom-proxy.list   个人强制代理（已迁移：dpdns、暴雪、scholar）
rules/bing-proxy.list     Bing/Live 中国站送回代理（10 条，必须排在 mscn / MicrosoftCN.list 之前）
rules/epic-download.list  Epic 游戏下载 CDN 直连（8 条，必须排在 epic.list 之前）
rules/steam-cdn-ip.list   Valve 下载 CDN 的 IP 段直连（23 条 IP-CIDR，补域名规则拿不到的连接）
rules/mirror-cdn-direct.list  GitHub/Docker/HF 国内加速站直连（17 条，两张清单都不落的域名）
rules/stun.list           WebRTC/STUN 防泄露规则（Clash 版用）
rules/mirror/             社区规则镜像（上游 blackmatrix7，MANIFEST.txt 记录来源）
scripts/sync-mirror.py    镜像同步脚本（跨平台；让 Claude/agent 跑它即可更新规则）
scripts/sync-mirror.ps1   镜像同步脚本（Windows 一键版）
```

> 📦 **规则数据源：.mrs 规则集，不用 geodata**。`base/clash_base.yml` 刻意不声明
> `geodata-mode` / `geox-url` —— 一旦声明，内核就要背 `geoip.dat` 17.3MB +
> `geosite.dat` 4.2MB + `GeoLite2-ASN.mmdb` ~9MB，且用一条 `GEOSITE` 规则也得全量加载。
> 改用 [meta-rules-dat](https://github.com/MetaCubeX/meta-rules-dat) 的 `.mrs` 分类文件后，
> 只下载真正引用到的 15 个分类，**实测总量约 780KB**（2026-08-14 逐个实测：`cn` 540KB、
> `proxy`(geolocation-!cn) 197KB、`cnip` 24KB、`ads` 8.1KB、`disney` 2.5KB、
> `mscn`(microsoft@cn) 2.0KB、`ai` 1.9KB、`youtube` 1.4KB、`applecn`(apple-cn) 1.3KB、
> `private` 742B、`gamescn`(category-games@cn) 585B、`netflix` 292B、
> `telegram` 274B、`telegramip` 145B、`bahamut` 136B）——差两个数量级，且 `.mrs`
> 是编译好的前缀树，匹配比 geodata 更快。
> ini 里写 `[]RULE-SET,<名字>` 引用，名字必须与 base 的 `rule-providers` 一致，改名要两边同步。
>
> ⚠️ **全仓库 Clash 配置里不得出现 `IP-ASN` 规则**：mihomo 只要遇到任意一条就会加载
> ASN mmdb，缺 `geox-url.asn` 时回落 GitHub releases 直连（启动时代理未起、国内 TLS
> 超时，整份配置测试失败）。为此 AI 分流改用派生表 `rules/ai-extra.list`，Telegram 改用
> `telegram` / `telegramip` 两个规则集。含 IP-ASN 的四张镜像表（AI-VPSDance / Copilot /
> OpenAI / Telegram）**现仅服务 `shadowrocket.ini`** —— Surge 语法不认 rule-providers，
> Shadowrocket 用自己内置的 GeoIP/ASN 库，不依赖 base。这四张表内容保持原样，勿删 ASN 行。

> ⚠️ **首次使用前必须先填充镜像**：仓库上传后立刻跑一次同步脚本（`python scripts/sync-mirror.py`，走代理时先设 `HTTPS_PROXY`），把 MANIFEST.txt 里登记的社区规则全部下载进 `rules/mirror/` 并提交推送——否则 ini 里的镜像链接是 404，转换会缺规则。以后想更新，对 Claude 说一句"按 MANIFEST 更新规则镜像"即可。

说明：6 个走代理的服务分组默认跟随「🔀机场or单个切换」总开关——在客户端切换这一处即可全局切换 机场↔自建；这个组末尾已展开全部节点，想固定某个单节点直接在里面选即可，服务组也能各自单独指定。已去掉自动测速组，节点保持订阅原始顺序（客户端若按延迟排序请关掉）。

三份配置共用同一套节点分组（机场/自建）和规则源，按客户端选一份即可：Clash 内核（桌面 Clash Verge / mihomo party / 软路由 OpenClash 通用）用 `sub-rules.ini`，想要极简用 `basic.ini`，iOS 上的 Shadowrocket 用 `shadowrocket.ini`。

## 节点分组机制

按**节点名关键字**区分来源：

- `✈️ 机场订阅`：当前机场节点名含 `奶爸 / 三网 / 移联 / 移动优化 / hinet / VNPT / IIJ / Residential / KT家宽 / v6` 任一关键字
- `🚀 遵纪守法小组`：其余所有节点（即自建节点）

机场组内部会先显示普通节点，再显示名称含半角 `x/X` 或乘号 `×` 后接 `3`、`10`、`20` 的节点；不把 `×0.5`、`×0.1` 或 `×30` 误识别为高倍率。这一排序只作用于机场组，不改变订阅中的节点名称或自建组。

> ⚠️ 当前机场专属标签取自你提供的节点清单；换机场或节点命名风格变化后，需同步修改所用配置中普通机场匹配、高倍率机场匹配和自建组排除条件里的关键字。
> ⚠️ 机场订阅附带的流量/到期/公告条目不是节点，通常不带上述标签；建议在前端“排除节点”填写 `剩余流量|距离下次重置|套餐到期|节点不通|高倍率节点|节点频繁故障|TG频道|官网`，避免这些条目被归入自建组。你之前提到要排除的官网和 TG 频道也包含在内。
> ⚠️ 转换时只挂机场订阅、没有自建节点（或反过来）会产生空组，部分客户端会报错——两类节点至少各有一个时才用完整版，否则用精简版。

## 使用方法

在 sub-web-modify 前端（或任意 subconverter 前端）里：

- **订阅链接**：机场订阅和自建节点链接都填上（多条用 `|` 分隔）
- **远程配置**：
  完整版 `https://raw.githubusercontent.com/utopia0051/my-sub-rules/main/config/sub-rules.ini`
  精简版 `https://raw.githubusercontent.com/utopia0051/my-sub-rules/main/config/basic.ini`
- **目标类型**：Clash（mihomo / Clash Verge Rev / mihomo party 通用）
- 建议追加参数：`udp=true`（WebRTC 走代理和 Telegram 语音需要 UDP）

```
https://你的后端/sub?target=clash&udp=true&url=<URL编码的订阅>&config=<URL编码的远程配置>
```

raw 访问不稳可用 jsDelivr 加速：`https://cdn.jsdelivr.net/gh/utopia0051/my-sub-rules@main/config/sub-rules.ini`

> **后端必须支持新协议（重要）**：老版 subconverter（含 tindy2013 官方 v0.9.0 和大量公共后端）遇到 Hysteria2 / VLESS-REALITY 链接会直接返回 400，**整份订阅转换失败**（实测验证）。自建节点里有这两类协议的话，务必用内置 mihomo 解析内核、2026 年仍活跃维护的 [SubConverter-Extended](https://github.com/Aethersailor/SubConverter-Extended)（完全兼容本仓库的 ini 模板）：
> `docker run -d --restart=always --name subconverter -p 25500:25500 aethersailor/subconverter-extended:latest`
> 公共后端能看到你的订阅链接和自建节点信息，有记录风险：临时可用该项目演示站 `https://api.asailor.org`，长期强烈建议自建。

> ⚠️ **自建后端必须把 `max_allowed_rulesets` 设为 `0`（否则整份远程配置被静默丢弃）**
>
> 2026-08-15 实测踩到：本仓库 `config/openclash.ini` 的 `ruleset=` 行数从 60 涨到 73 后，后端返回的 yaml 变成了 ACL4SSR 那套 `🔰 节点选择` / `♻️ 自动选择` / `🎥 NETFLIX` 分组，**且完全没有 `dns:` 段**——`clash_rule_base`、`custom_proxy_group`、`ruleset` 全部没生效，用的是后端内置默认模板，而 HTTP 状态码依然是 **200**，没有任何报错。
>
> 因果链（`asdlokj1qpi233/subconverter` 源码）：`src/handler/settings.h:67` 的编译期默认值是 `maxAllowedRulesets = 64`；`base/pref.example.toml:339` 也写着 `max_allowed_rulesets = 64`（而 `pref.example.yml` / `pref.example.ini` 里都是 `0`）；`src/main.cpp:122-141` 的 pref 选择顺序是 **toml 优先**，官方 docker 镜像里只带 `pref.example.*`，首次启动会把 `pref.example.toml` 复制成 `pref.toml`——所以 **docker 部署默认就是 64**。超限时 `src/handler/settings.cpp:1248` 只写一行 `LOG_LEVEL_WARNING` 就 `return -1`，而 `src/handler/interfaces.cpp:469` 是 `if (loadExternalConfig(...) == 0)`，非 0 就跳过整个分支。
>
> **后果远不止分组名变样**：生成的 yaml 里没有 base 的 `dns` 段，OpenClash 会因 `dns.nameserver` 为空触发 `yml_change.sh:775-779` 的兜底，塞进 `114.114.114.114 / 119.29.29.29 / 8.8.8.8 / 1.1.1.1` 并加上 fallback，`proxy-server-nameserver` 同样被 806 行补成这四个——**混合国内明文 DNS，正是本仓库要防的泄露**。插件日志里会出现「检测到 DNS 选项下的 Nameserver 未设置服务器，开始补全…」与「【Respect-rules】启用时 Proxy-server-nameserver 必须配置…」两条提示，看到它们就该怀疑这里。顺带那份回退配置有 10217 条规则 / 527KB，对低配软路由也不友好。
>
> 改法（容器名按 `docker ps` 实际的填）：
>
> ```bash
> docker exec subconverter grep -n 'max_allowed' /base/pref.toml      # 应看到 = 64
> docker exec subconverter sed -i 's/^max_allowed_rulesets *= *64/max_allowed_rulesets = 0/' /base/pref.toml
> docker restart subconverter                                        # pref 只在启动时读
> ```
>
> `0` 在 `settings.cpp:1248` 的 `if(global.maxAllowedRulesets && ...)` 里会短路成「不检查」。若容器里是 `pref.yml` / `pref.ini`，语法分别为 `max_allowed_rulesets: 0` 和 `max_allowed_rulesets=0`。
>
> **必须持久化**：`docker exec sed` 改的是容器可写层，`docker pull` 新镜像或 `docker rm` 重建后会回到镜像默认的 64，且没有任何提示，只表现为分组又变样。把文件拷到宿主机再挂载进去，完整流程见下方「自建 subconverter 后端的 pref 维护」。
>
> 验证：`curl -s 'http://127.0.0.1:25500/sub?target=clash&url=<任意节点>&config=<本仓库 ini 的 raw URL>' | grep -E '^\s+- name:|^dns:'`，出现 `dns:` 与 `🔀机场or单个切换` 那套分组才算通。仓库侧 `scripts/check-encoding.py` 已内置 `ruleset=` 行数检查（阈值 60 提醒 / 64 硬线），`--strict-ruleset` 参数可把超限当错误。

### 自建 subconverter 后端的 pref 维护

以下是 2026-08-15 在本项目的自建后端上实际走通的完整流程（docker 部署，镜像 `asdlokj1qpi23/subconverter:latest`，后端版本 `v0.9.9-6e94f49`）。示例容器名为 `subconverter`，按 `docker ps` 里的实际名字替换。

**理解前提：`pref.toml` 默认不在镜像里。** `src/main.cpp:122-141` 的 pref 选择顺序是 `pref.toml` → `pref.yml` → `pref.ini`，都不存在就把 `pref.example.toml` 复制一份成 `pref.toml`。官方镜像只带三份 `pref.example.*`，所以容器**首次启动时自动生成**了 `/base/pref.toml`，它只存在于容器的可写层。判断依据是文件时间戳：

```bash
docker exec subconverter ls -l /base | grep -i pref
# pref.example.ini/.toml/.yml 是镜像构建时间，pref.toml 是容器首启时间 -> 可写层
```

可写层的寿命跟容器绑定。`docker restart` 不影响它，但 `docker rm` 后重建、或 `docker pull` 新镜像再重建，可写层就没了，新容器又会从 example 复制一份全新的 `pref.toml`，所有改动归零。所以流程分两步：先改、再持久化。

**第一步：改容器里的 pref**

```bash
docker exec subconverter grep -n 'max_allowed' /base/pref.toml
docker exec subconverter sed -i 's/^max_allowed_rulesets *= *64/max_allowed_rulesets = 0/' /base/pref.toml
docker exec subconverter grep -n 'max_allowed' /base/pref.toml   # 必须回显 = 0
docker restart subconverter && sleep 3 && curl -s http://127.0.0.1:25500/version
```

**第二步：拷到宿主机并挂载回去**

```bash
mkdir -p /opt/subconverter
docker cp subconverter:/base/pref.toml /opt/subconverter/pref.toml
grep -n 'max_allowed_rulesets' /opt/subconverter/pref.toml   # 确认是 0，再往下做
```

⚠️ **上面这条 grep 没确认之前，不要执行任何删容器的操作**，否则改动就丢了（重启会重新从 example 生成，但又变回 64）。

接着看当初容器是怎么起的：

```bash
docker inspect subconverter --format '{{index .Config.Labels "com.docker.compose.project.working_dir"}}'
```

有输出（一个路径）= docker compose 起的。去那个目录给服务加两行 `volumes`，然后 `docker compose up -d`，compose 会自己重建容器：

```yaml
services:
  subconverter:
    image: asdlokj1qpi23/subconverter:latest
    container_name: subconverter
    ports:
      - "25500:25500"
    volumes:
      - /opt/subconverter/pref.toml:/base/pref.toml:ro
    restart: always
```

输出为空 = `docker run` 起的，需要手动重建。先把原始参数捞出来（端口映射必须照抄，反代指向的端口不能变）：

```bash
docker inspect subconverter --format '{{json .Config.Cmd}} {{json .HostConfig.PortBindings}} {{json .Config.Env}}'
docker rm -f subconverter
docker run -d --restart=always --name subconverter \
  -p 25500:25500 \
  -v /opt/subconverter/pref.toml:/base/pref.toml:ro \
  asdlokj1qpi23/subconverter:latest
docker exec subconverter grep -n 'max_allowed_rulesets' /base/pref.toml   # 应为 0
curl -s http://127.0.0.1:25500/version
```

`docker rm -f` 会中断服务十几秒，期间订阅转换不可用；这一步不可逆，所以前面要先确认宿主机那份文件存在。

**第三步：关掉 debug 日志（可选）**

镜像默认 `log_level = "debug"` + `print_debug_info = true`，日志量很大。挂载之后直接编辑宿主机上的文件即可（`:ro` 只禁止容器内改写，宿主机照常可改）：

```bash
sed -i 's/^log_level = "debug"/log_level = "info"/; s/^print_debug_info = true/print_debug_info = false/' /opt/subconverter/pref.toml
grep -n 'log_level\|print_debug_info\|max_allowed_rulesets' /opt/subconverter/pref.toml
docker restart subconverter && sleep 3 && curl -s http://127.0.0.1:25500/version
```

预期回显 `log_level = "info"` / `print_debug_info = false` / `max_allowed_rulesets = 0` 三行。**两个都要改**：`src/handler/settings.cpp:518-519` 是 `if(global.printDbgInfo) global.logLevel = LOG_LEVEL_VERBOSE; else switch(hash_(log_level))`——`print_debug_info` 为真时直接顶到 `VERBOSE`，`log_level` 那一行整个被跳过，只改一个等于白改。

**日常维护**：改任何 pref 项都是「编辑 `/opt/subconverter/pref.toml` → `docker restart subconverter`」，pref 只在启动时读，不重启不生效。`max_allowed_rules` 与 `max_allowed_download_size` 在 example 里本来就是 `0`，不用动——所以 8 万条规则、4MB 输出的 `sub-rules.ini` 一直正常，被卡住的只跟 `ruleset=` 的**行数**有关。

## 完整版分组一览

| 分组 | 默认 | 说明 |
|---|---|---|
| 🔀机场or单个切换 | 机场订阅 | **一键总开关**：切它=全局切换 机场↔自建；也可直接下拉选单个节点（末尾已展开全部节点）；下方服务组默认跟随 |
| ✈️ 机场订阅 | — | 机场节点池（按名字关键字筛选） |
| 🚀 遵纪守法小组 | — | 自建节点池（关键字取反） |
| 🌍 国外网站 | 🔀机场or单个切换 | 国外通用流量总开关（原 Proxies 的切换职责，但不再混入散节点） |
| 🤖 AI 服务 | 🔀机场or单个切换 | OpenAI/Claude/Gemini/Copilot；建议手动固定落地干净的那组 |
| 🍎 Apple | 🔀机场or单个切换 | App Store/Apple ID/iCloud/媒体商店——**美区 ID 手动选美国节点**；push/时间/系统更新仍直连 |
| 📺 流媒体 | 🔀机场or单个切换 | YouTube/Netflix/Disney+/HBO/巴哈姆特等合集 |
| 📲 Telegram | 🔀机场or单个切换 | 含 IP 段与进程规则 |
| 🔒 隐私防护 | REJECT | STUN/WebRTC 拦截，见防泄露说明 |
| 🛑 广告拦截 | REJECT | AdvertisingLite + BanProgramAD + Hijacking（openclash 用 `RULE-SET,ads`） |
| 🎯 全球直连 | DIRECT | 局域网/个人直连/国内域名/国内 IP |
| 🐟 漏网之鱼 | 🔀机场or单个切换 | 未匹配流量兜底 |
| GLOBAL | 🔀机场or单个切换 | 仅 Clash「全局模式」用；**已显式列出全部 12 个分组**（安卓 CMFA 的分组列表可见性依赖这个）+ 全部节点，可直接选任意单节点（规则模式不参与分流） |

> **关于 Clash「全局模式」**：全局模式是客户端左上角的模式切换（规则/全局/直连）。配置里已**显式定义 GLOBAL 组，成员为「全部 12 个分组 + 全部节点 + DIRECT」**，所以切到全局模式时能直接选任意单节点。但要注意：全局模式会让所有流量走 GLOBAL、**绕过这里全部分流与防泄露规则**，不建议日常用；且此时**不要选中 `🛑 广告拦截`**（该组只有 REJECT/DIRECT，选中等于全部流量被拦、直接断网）。想固定某个单节点又保留分流/防泄露，建议留在规则模式、在「🔀机场or单个切换」里选即可，效果等同。（Shadowrocket 是 Surge 格式，全局路由用 App 顶部的节点选择器、本就能选任意节点，不吃 GLOBAL 组，故未加。）

> **⚠️ 安卓 CMFA 必须把所有分组写进 GLOBAL**：Clash Meta for Android 的分组列表**只列 GLOBAL 成员里属于「组」的项**（`core/src/main/golang/native/tunnel/proxies.go` 的 `QueryProxyGroupNames`：取 `GLOBAL` 的成员逐个判断，非组的节点跳过），而不是列配置里定义的全部 `proxy-groups`。所以 GLOBAL 若只写 3 个组，其余服务组（🌍/🤖/🍎/📺/📲/🔒/🛑/🐟/🎯）在安卓端**全部不可见**，规则照常分流但没法手动切；桌面版 Clash Verge 不受影响（它直接读 `/proxies` API 列出所有组）。反直觉的一点：配置里**不写** GLOBAL 时 mihomo 会自动生成一个包含全部节点+全部组的 GLOBAL，CMFA 反而什么都能看到——手写 GLOBAL 才需要自己补全。`proxy_group_order` 只影响显示顺序，救不了这个。
>
> 当前各配置在 CMFA 的可见分组数（规则模式 / 全局模式）：`sub-rules.ini`、`sub-rules-adblock.ini` = 12 / 13；`jichang-rules.ini`、`dangevip-rules.ini` = 10 / 11；`basic.ini` = 2 / 3。全局模式多出的一项是 GLOBAL 自己。两份 `openclash*.ini` 只用于软路由，不进安卓客户端，故不在此列（它们的 GLOBAL 同样列全了分组，无害）。

规则优先级（自上而下）：局域网 → **个人自定义（直连/代理/屏蔽）** → STUN 防护 → AI → 广告拦截 → **抖音直播直连** → Telegram → 流媒体 → 国外合集 → 国内直连 → GEOIP CN → 兜底。个人规则永远最先匹配，社区规则误杀/漏杀都能在 `rules/` 里一票否决。

> 为什么抖音直播那张表排在广告拦截**之后**而不是最前面：`snssdk.com` 这个域下既有直播 API 和弹幕长连接，也有 25 条广告埋点子域（`i.` `log.` `mcs.` `pangolin.` `xlog.` `temai.` 等，见 `AdvertisingLite.list`）。整域直连若排在广告段之前，会把那 25 条一起放行。排在广告段之后，广告子域先被 REJECT，剩下的直播流量再落到直连，两边都不牺牲。
>
> 抖音规则为什么拆成两个文件：候选 70 条按「`geosite:cn` 是否已覆盖」二分。`geosite:cn` 已有的 58 条进 `douyin-live.list`，只给走 `China.list` 的 6 份配置引用；`geosite:cn` 也缺的 12 条（火山版 `hotsoon*`、`bytesyscdn` 等）进 `custom-direct.list`，因为那张表被全部 8 份配置共享，两份 `openclash*.ini` 靠它才拿得到。`bytednsdoc.com` 是第三种情况：`geosite:cn` 里有，但 `AI-VPSDance.list` 收了它的子域且 AI 段排得更早，只有 `custom-direct.list`（第 2 段）抢得回来，所以那张表的抖音段共 13 条。两个文件互斥不重叠：6 份主配置合起来仍是完整 71 条覆盖，而 `openclash.ini` 一行不改、只多拿它真正需要的 13 条，不必为 58 条冗余规则多下一张表。新增抖音域名时照此判据归类（`custom-direct.list` 排在广告段之前，放进去的域名必须与三张广告表零冲突，所以 `snssdk.com` 只能留在 `douyin-live.list`）。

精简版只有 `🚀 遵纪守法小组`（全部节点混在一起）和 `🔒 隐私防护` 两个组，其余规则直接落 DIRECT/REJECT，结构与旧 basic.ini 完全一致。

## Shadowrocket（iOS）专用说明

Shadowrocket 不是 Clash 内核，不吃 `sub-rules.ini` 那份 clash 配置（里面的 `dns`/`tun` 段是 mihomo 专用）。iOS 上单独用 `config/shadowrocket.ini`：

- **转换目标必须选 `Surge (ver 4)`**：实测老版 subconverter 后端不支持 `target=shadowrocket`（直接 400），而 Shadowrocket 原生兼容 Surge 配置格式，走 Surge 目标最稳。
- **远程配置**填 `https://raw.githubusercontent.com/utopia0051/my-sub-rules/main/config/shadowrocket.ini`
- 转换出来的订阅链接导入 Shadowrocket 即可；节点分组、机场/自建拆分、AI/流媒体/广告/隐私分流与 Clash 版完全一致。

**为什么 iOS 上防泄露反而更省事**：Shadowrocket 在 iOS 上本身就是全局 VPN（utun），所有流量含 UDP 天然走隧道——不需要像桌面那样纠结 TUN 开关，STUN 拦截规则直接生效。防 DNS 泄露靠 base 模板里的 DoH（`dns-server = https://...`）+ 关闭 IPv6，已配好。

两个与 Clash 版的技术差异（已在配置里处理好，仅供了解）：STUN 的端口规则在 Surge 的外部 RULE-SET 里会被丢弃，所以 `shadowrocket.ini` 把它们**内联**进规则段；社区规则集里的 IP-ASN/进程规则转 Surge 时也会被过滤（无害，覆盖略减）。

## OpenClash（软路由）专用说明

OpenClash 是 OpenWrt 上的 mihomo 内核插件。有三份配置可选：

- **性能够的软路由** → 直接用完整版 `config/sub-rules.ini`（和桌面同一份，规则最全）。
- **性能弱的软路由（推荐）** → 用软路由精简版 `config/openclash.ini`。它把 Global/China/AdvertisingLite 等大体量域名表换成 **`.mrs` 规则集**——`RULE-SET,proxy`（geolocation-!cn）一条规则顶 Global 的 3.4 万条，靠内核加载的二进制前缀树匹配，**inline 规则量从几万条降到约几百条**，内存负担骤降。精华小表（AI 全套小表、金融/Emby/ACG、防泄露含 `STUN.list`、NTP/PT/远程桌面等特殊直连）全部保留，砍掉的只是大社区表、用 `.mrs` 规则集等效替代。节点全部 **select 手动选**（无自动测速组）。
  远程配置：`https://raw.githubusercontent.com/utopia0051/my-sub-rules/main/config/openclash.ini`
  代价：首次需下载 15 个 `.mrs` 分类文件，**实测总量约 780KB**（明细见上方「规则数据源」）。相比早先的 geodata 方案（21MB+ 且要额外拖 ASN mmdb）省两个数量级；请求数从 3 个变 15 个，但单文件小、失败重试代价低，且都配了 `proxy: DIRECT`，订阅失效时规则集照常更新。
- **弱软路由 + 只挂机场订阅（没有自建节点）** → 用 `config/openclash-jichang.ini`。分流规则与 `openclash.ini` 相同（同一套 `.mrs` 精简规则、同样的防泄露），区别只在节点分组：去掉 `🔀机场or单个切换` 和 `🚀 遵纪守法小组`，只留一个 `✈️ 机场订阅` 组，普通节点在前、名称含 `x3`/`x10`/`x20` 或 `×3`/`×10`/`×20` 的高倍率节点在末尾，共 **10 个分组**。
  远程配置：`https://raw.githubusercontent.com/utopia0051/my-sub-rules/main/config/openclash-jichang.ini`
  为什么需要单独一份：`openclash.ini` 的机场组和自建组靠**节点名关键字**互补切分，只挂机场订阅时自建组匹配不到节点，subconverter 不会删空组、而是塞一个 `DIRECT` 占位——面板里就多出一个「选中即直连」的壳组，误点等于全部流量裸奔。本配置只建机场组，用互补匹配覆盖全部节点，并将名称含 `x3`/`x10`/`x20` 或 `×3`/`×10`/`×20` 的节点追加在末尾。
- **弱软路由 + 只挂自建节点（多个单节点组成的订阅）** → 用 `config/openclash-dange.ini`。分流规则与 `openclash.ini` 相同，只留一个 `🚀 遵纪守法小组`，用 `.*` 收取订阅里的所有节点，不按名称关键字过滤；适合自建订阅独立导入，避免空的机场组。节点为 `select` 手动选择。
  远程配置：`https://raw.githubusercontent.com/utopia0051/my-sub-rules/main/config/openclash-dange.ini`

> `openclash-jichang.ini` 与其余配置一样是**独立的一份**，直接改它即可，没有生成脚本。它的规则段与 `openclash.ini` 内容相同、分组结构与 `jichang-rules.ini` 相同，但三份互不派生：改任一份都不会自动同步到另外两份。所以调整「所有 Clash 配置都该改」的东西（新增规则源、改优先级、换 base 模板）时，记得把同样的改动也过一遍其余同类配置。

填法：OpenClash → 配置订阅 → 添加订阅，地址填订阅转换链接，**弱路由请把远程配置指到 openclash.ini**（不要误用完整版）：
`.../sub?target=clash&udp=true&url=<订阅>&config=https://raw.githubusercontent.com/utopia0051/my-sub-rules/main/config/openclash.ini`

关键在 OpenClash 面板的几个开关，配对了防泄露 base 才生效（这是 OpenClash 版的"别让客户端覆盖配置 DNS"）：

1. **运行模式选 Fake-IP（增强模式）**——和 base 模板一致。
2. **让 OpenClash 用配置文件的 DNS**：在「插件设置 → DNS」里**关闭"自定义上游 DNS 服务器"**。开着它 OpenClash 会用自己的 DNS 顶掉我们 base 里的 fake-ip + DoH，防泄露就失效了。关掉后它遵循配置文件的 `dns` 段（加密 DoH + geosite 分流解析），DNS 泄露防护才成立。
   同时**关闭「附加上游 DNS」和「追加默认 DNS」**（两者默认都是开！）：前者把 WAN 口运营商 DNS 与网关 IP 追加进 `dns.nameserver`，后者往 `default-nameserver` 追加——都会静默污染 base 里的 DoH 配置。
3. **「遵守路由规则(respect-rules)」必须开**：`yml_change.sh` 第 500 行是 `Value['dns']['respect-rules'] = respect_rules`，**无条件赋值**（不是"仅当未设置时"）。UCI 开关关着的话，base 里的 `respect-rules: true` 会被改成 `false`，境外 DoH 兜底（1.1.1.1 / 8.8.8.8）就变成明文直连、国内基本不通。验证：`grep -n "respect-rules" /etc/openclash/<你的配置>.yaml`。
4. **GEO 数据库订阅四项全关、「启用 GeoIP Dat」保持关**：本仓库已改用 `.mrs` 规则集，不需要任何 GEO 文件。四个「检查并更新」按钮也不要点（geoip.dat 17.3MB / geosite.dat 4.2MB，白占闪存）。
5. **软路由是网关，全屋流量含 UDP 天然都过 OpenClash**——所以和 iOS 一样，防 WebRTC 泄露不用纠结 TUN 开关，🔒 隐私防护的 STUN 拦截直接生效。
6. base 里的 fake-ip-filter 会随配置生效：121 条手写条目 + 一条 `rule-set:private`（复用已有的 742B `private` 规则集，等于再加 130 条，含 96 条 `in-addr.arpa`/`ip6.arpa` 反向解析域与 18 个路由器面板域）。若 OpenClash 面板另有 fake-ip 过滤追加项，两者合并、不冲突（实测面板会追加一条 `rule-set:oc-cn-domain`）。
   注：`oc-cn-domain` 是面板开启「绕过中国大陆 IP」后自动注入的 rule-provider，内容与 base 里的 `cn` 同为 `geosite/cn.mrs`（约 540KB 重复）。刻意不复用它——那是插件内部命名，升级可能变，稳定性优先。
7. **`allow-lan`**：共用 base 默认 `false`（桌面安全）；OpenClash 作网关时必须允许局域网访问。面板一般会强制改成 `true`——**不要关掉这项覆写**。（实测某台 OpenWrt 上 OpenClash 会整段重建监听配置：端口与绑定地址都由面板生成，base 里的 `mixed-port` / `allow-lan` 不参与。但这依赖 OpenClash 版本与面板设置，不保证所有环境一致，务必自行验证。）验证：`netstat -tlnp | grep -i clash`，绑定地址应为 `:::` 或 `0.0.0.0`；若是 `127.0.0.1` 则未覆写，局域网设备会连不上，需把生成配置里的 `allow-lan` 改为 `true`（用「严格跟随配置文件」时常见）。
8. **不再需要 ASN 数据库**：Clash 侧全部配置已剔除 `IP-ASN`（AI 走 `rules/ai-extra.list`，Telegram 走 `telegram`/`telegramip` 规则集），base 也不再声明 `geox-url`。验证运行配置里应查不到这两项：`grep -nE "geox-url|IP-ASN" /etc/openclash/<你的配置>.yaml`。若查到 `geox-url`，说明是面板的 GEO 订阅项在注入（对应 UCI 的 `geo_custom_url` / `geosite_custom_url` / `geoip_custom_url` / `geoasn_custom_url`），把「GEO 数据库订阅」四项关掉即可。
9. **不引用纯进程名规则表**：`Applications.list` / `CFnat.list` / `RemoteDesktop.list` 三张表 100% 是 `PROCESS-NAME` 规则（共 181 条），软路由作网关只看到局域网设备的 IP 包、取不到对端进程名，且面板「进程规则」设为 `off`，这些规则永远匹配不到却会被内联进 YAML 白占内存，所以两份 openclash 配置都不引用它们。`DMCA-Sensitive.list` 保留（仅 17 条 PROCESS，另有 1092 条域名/IP 规则有效）。桌面/移动端配置仍引用这三张表（base 里 `find-process-mode: strict`，那边真实生效），所以 `rules/mirror/` 下的文件保持原样。
10. **验证 `.mrs` 规则集是否就位**：`ls -lh /etc/openclash/ruleset/`，应有 15 个文件、总量约 780KB。若某个为 0 字节或缺失，说明下载失败——在「覆写设置 → 常规」把 **Github 地址修改** 设成 CDN（`https://testingcf.jsdelivr.net/`），或直接检查 base 里写死的 jsDelivr 地址是否可达。

验证同桌面：`dnsleaktest.com` 只出现落地节点 DNS，`browserleaks.com/webrtc` 不出现真实 IP。

## 防泄露使用须知（重要）

（以下针对**桌面 Clash 客户端**；iOS/Shadowrocket 见上一节，无需这些步骤。）

配置只解决一半，客户端上还要两步：

1. **开启 TUN 模式**（Clash Verge Rev / mihomo party 的 TUN/虚拟网卡开关）。WebRTC 走 UDP，只开"系统代理"时这些流量根本不进内核，谁也拦不住。模板已带好 TUN 参数（`auto-route` + `dns-hijack any:53` + `strict-route`）。
2. **不要在客户端里再开"DNS 覆写"**，避免覆盖模板里的防泄露 DNS（Clash Verge Rev：设置 → 关闭 DNS 覆写；mihomo party：使用配置自带 DNS）。

> 桌面端与软路由共用同一份 `base/clash_base.yml`，所以桌面也是 `.mrs` 规则集方案：首次启动会下载 15 个分类文件（约 780KB，写在 `rule-providers`，全部 `proxy: DIRECT`），**不需要 geodata，也不需要 ASN mmdb**。客户端里若有"GeoIP/GeoSite 数据库更新"之类的按钮，不用点。

验证（开好 TUN 后逐项测）：

- DNS 泄露：`dnsleaktest.com` 扩展测试 → 只应出现落地节点地区的 DNS
- WebRTC 泄露：`browserleaks.com/webrtc`、`ipleak.net` → 不应出现真实公网 IP（这些检测站已在 `leak-test.list` 里强制走代理，看到的是统一节点 IP）
- IPv6：模板默认关闭（v6 直连绕过是常见泄露源），需要时在 base 里自行打开

**副作用**：拦 STUN 可能影响视频会议/语音（Meet、Discord、微信语音等）。会议连不上时把 `🔒 隐私防护` 切到节点组或 DIRECT，或在 `custom-direct.list` 里只为特定会议域名加白。

## 可选：硬核去广告配置 config/sub-rules-adblock.ini

平时用 `sub-rules.ini` 就够了（已有 AdvertisingLite + BanProgramAD + Hijacking 三层去广告）。如果哪天想要更狠的去广告，把前端远程配置换成 `config/sub-rules-adblock.ini` 即可——它就是完整版**多引用了一个** [Cats-Team/AdRules](https://github.com/Cats-Team/AdRules)（约 17 万条，中文区最激进的去广告规则之一），其余分组/防泄露/节点逻辑与 `sub-rules.ini` 完全一致。

- 远程配置：`https://raw.githubusercontent.com/utopia0051/my-sub-rules/main/config/sub-rules-adblock.ini`
- 代价：规则体量大（AdRules 约 6MB，内联后配置更大、mihomo 内存占用略高）、误杀率比 Lite 版高。被误杀的域名加进 `custom-direct.list` 放行即可。
- AdRules 已登记进 MANIFEST 的"可选镜像"区，首次同步会一并下载备好（防跑路）；主配置 `sub-rules.ini` **不引用**它，不受影响。
- 维护：`sub-rules-adblock.ini` 是 `sub-rules.ini` 的派生版（唯一区别是多一行 AdRules 引用）；主配置改动后如需同步，让 agent 重新生成即可。

> 🚧 **规则更新护栏（给未来的 agent 和我自己）**：凡是"拦截凶猛 / 误杀率高"的规则（AdRules 这类硬核去广告是典型），**必须经用户明确确认才能加进 `config/` 下的主配置**（sub-rules / basic / shadowrocket / openclash / openclash-jichang）。日常"更新规则镜像"只是刷新已登记镜像的内容，**绝不允许顺手把这类规则塞进主配置**。它们的正确归宿是独立的 `config/sub-rules-adblock.ini` 或 MANIFEST 的〔需用户确认〕清单。完整清单见 `rules/mirror/MANIFEST.txt` 末尾。

## 自定义规则维护

- 直连加白 → `rules/custom-direct.list`；强制代理 → `rules/custom-proxy.list`
- 需要个人屏蔽规则时新建 `rules/custom-reject.list` 并挂到 `🛑 广告拦截` 组（原 YY 屏蔽包已按需求移除）。注意它要排在广告镜像表之后，避免父域规则放行广告子域。
- 一行一条 Clash classical 规则，`#` 注释；改完 push，客户端更新订阅即生效（转换时实时拉取）
- **每张自维护表的来源都写在文件头的「上游来源与复查方式」注释块里**：上游仓库名 + 完整 raw URL + 采集日期 + 复查命令 + 已剔除项及剔除理由。想知道某条规则从哪来、要不要跟进上游更新，先看对应 `.list` 的文件头，再看 `rules/mirror/MANIFEST.txt` 的〔自维护规则表〕段（那里按表登记了筛选流程与全部否决项）。⚠️ 自维护表**不登记成 MANIFEST 的下载行**（不写 `文件名<TAB>URL`）—— 它们是从上游大表里人工挑出的子集，`sync-mirror.py` 整表覆盖会把筛选结果冲掉；`scripts/sync-mirror.py:84` 会把任何非 `#` 开头的行当成待下载镜像，所以来源登记必须全部是注释。
- `rules/ai-extra.list` 是**派生表，不要手改**：由 `scripts/sync-mirror.py`（或 `.ps1`）在同步镜像后自动生成——读 `rules/mirror/` 下的 AI-VPSDance / Copilot / OpenAI 三表，合并、按规则全文去重、剔除 6 条 `IP-ASN`，输出约 296 条。想调整 AI 覆盖面就改上游镜像或 MANIFEST，然后重跑同步脚本；手工编辑会在下次同步时被覆盖。
- `rules/mirror/` 下的四张含 ASN 的表（AI-VPSDance / Copilot / OpenAI / Telegram）保持原样，别删 ASN 行——`shadowrocket.ini` 还在直接引用它们，Shadowrocket 用自己内置的 ASN 库。
- `rules/epic.list`（31 条）+ `rules/epic-download.list`（8 条）是一对，分工为**下载直连、浏览访问走代理**。判据：Epic 的商城页面、启动器登录、账号与社区在国内直连很差甚至连不上，必须代理；而游戏包下载走 CloudFront / Fastly / Akamai / Cloudflare，这四家在国内都有可用边缘节点，直连能吃满宽带，几十 GB 的包走机场既慢又按流量计费。`epic.list` 的域名来源是 MetaCubeX/meta-rules-dat 的 `geosite/epicgames`（30 条）与 blackmatrix7 `Epic.list` 独有的 `helpshift.com`，再加 `epicgames.net` / `unrealengine.net` 两个上游都缺的官方域；`epic-download.list` 取自 Aethersailor 的 `Game_Download_CDN.list` Epic 段与 SukkaW/Surge 的 `game-download.txt`，两份来源交叉一致。**位置铁律：`epic-download.list` 必须排在 `epic.list` 之前** —— 后者的 `DOMAIN-SUFFIX,epicgames.com` 会把 `download*.epicgames.com` 抢走，排晚一步整表失效；两者又都必须在**广告段之后、大表之前**（前者避免 `tracking.*` 埋点被父域放行，后者避免被 `akamaized.net` / `fastly-edge.com` 之类泛 CDN 后缀抢走）。注意 `fortnite-vod.akamaized.net` 刻意留在代理侧：它是商城里的游戏预告片点播流，属"浏览访问"；`epicgamescdn.com` 则整域移到下载表（该域即下载分发用）。腾讯云节点 `epicgames-download1-1251447533.file.myqcloud.com` 不写：父域 `myqcloud.com` 已被 `geosite:cn` / `China.list` 收为直连。此前 README 里"整表否决 `game-download.txt`，理由是 Epic 段与始终代理冲突"的结论已作废（2026-08-14 按新决策改为下载直连），但其余游戏平台的下载域仍不取 —— 暴雪 / 育碧 / 任天堂 / PlayStation 没有国内 CDN，改直连只会更慢。
- **七条内联直连规则**（不放进任何 `.list`，直接写在 8 份 ini 里）：`snssdk.com`、腾讯三件套 `qpic.cn` / `qlogo.cn` / `gtimg.cn`、铁路运营商三条 `12306.cn` / `10086.cn` / `189.cn`。共同点是它们都既不在 `geosite:cn`（111304 条）也不在 `geolocation-!cn` / `Global.list` / `China.list`，不加就一路落到兜底组走代理；而它们的子域里又混有广告埋点，所以只能内联在广告段之后，不能写进排在广告段之前的 `custom-direct.list`。各自的污染源：`snssdk.com` 有 9 条 `category-ads-all` 埋点，`qpic.cn` 有 `AdRules` 的 `gvideo.` / `mmgame.`，`qlogo.cn` 有 `AdvertisingLite` 的 `gu.` / `py.` / `py2.`，`gtimg.cn` 有 8 条（含广点通 `pgdt.gtimg.cn`），`12306.cn` 有 `ad.12306.cn`（三张广告表都收），`10086.cn` 有 `go.10086.cn`，`189.cn` 有 `analytics.tv189.cn`。注意 `gtimg.com` 已被 `China.list` 收录，只有 `.cn` 版需要手动补。
- **刻意不加 `DOMAIN-SUFFIX,gov.cn`**：广告表里有 8 条仿冒政务域（`00-gov.cn` / `meituangov.cn` / `leshigov.cn` / `adacgov.cn` 等），父域规则会把它们全部放行；而政务站本来就基本不受代理影响，收益不抵代价。无广告污染的 `12315.cn` / `govapp.cn` / `chinatelecom.com.cn` 已放进 `custom-direct.list`。
- `rules/riskcontrol-direct.list` 是自维护表（6 条）：国内风控 / 反欺诈 / 推送 SDK 直连。银行 App 在登录、改密、转账、实名认证时会调这些 SDK 做设备指纹与行为验证，走代理会因出口 IP 与设备特征不一致被判异常（收不到验证码、转账被拦）。其中 `dingxiangyun.com` / `antpay.com` / `miot-spec.com` 解析到 Cloudflare，因此不在 `geosite:cn` 里，原本一路走代理。8 份配置都引用，紧随 `finance-direct.list`（广告段之前 —— 这 6 条与广告表冲突数实测为 0）。**新增条目前务必确认它没被广告表收录**：极光推送、友盟、腾讯鹰眼都在广告表里，刻意不收。
- `rules/finance-direct.list` 现分两段：境外银行（汇丰 / 众安）与**国内银行 16 条**。后者的加入判据是 `geosite:cn` 对 `.com.cn` 收录不全 —— 工行 `icbc.com.cn`、中行 `boc.cn`、浦发、兴业、民生、广发、华夏与一批城商行/农商行都不在 `geosite:cn` 也不在 `China.list`。已在里面的（招行 / 建行 / 农行 / 邮储 / 交行 / 光大等）不重复收录。
- `rules/tunnel-direct.list` 是自维护表（5 条）：组网 / 隧道工具直连。Cloudflare Tunnel 三条一套（`DST-PORT,7844` + `IP-CIDR,198.41.192.0/24` + `IP-CIDR,198.41.200.0/24`，缺一条隧道可能建不起来）、Tailscale 的 `SRC-PORT,41641`（**全仓库唯一一条源端口规则**，其余都是 `DST-PORT`）、FinalShell 授权校验的 `IP-CIDR,5.5.5.5/32`。这些流量本身端到端加密，直连不损隐私，套代理反而打洞失败退化成 DERP 中继或校验超时。线索来自 `Aethersailor/Custom_OpenClash_Rules` 的 `Custom_Direct.list`；因为是端口与 IP 段规则，`geosite`/`geoip` 分类里没有对应条目，实测本仓库 1592 条 IP 规则对这两个 Cloudflare 网段的覆盖数为 0。8 份配置都引用，紧随 `riskcontrol-direct.list`；`shadowrocket.ini` 额外把 `DST-PORT,7844` / `SRC-PORT,41641` 内联一遍（Surge 系 `RULE-SET` 会丢弃端口规则）。
- **刻意不采用 `Custom_Port_Direct.yaml` 那类全端口直连**：同一项目里那三条 `DST-PORT,1-79` / `81-442` / `444-65535` 等于「除 80/443 外全部直连」，会把我们防 WebRTC 泄露的 `3478` / `5349` / `19302-19309` 全部放行，与本仓库的防泄露设计正面冲突。以后从任何模板抄端口规则时，先确认它不覆盖这几个 STUN 端口。
- **Apple 大陆 CDN 直连（`applecn` / `mirror/AppleCN.list`，164 条）**：来源是 `geosite:apple-cn`，逐条比对确认与 Loyalsoldier/clash-rules 的 `apple.txt` 完全一致（差集 0），mrs 只有 1.3KB。需要它的原因是这 164 条**全部**落在 `geolocation-!cn`（`suffix:apple.com`），不点名就会被 `RULE-SET,proxy` / `Global.list` 抢走 —— 软路由上 133 条、桌面端 90 条在走代理。实测这批域名解析到的都是国内 CDN：`mesu` / `swcdn` / `swscan.apple.com`（系统更新描述文件与更新包，解析到 `202.102.11.x` / `58.220.x`，走代理白烧机场流量）、`ocsp` / `ocsp2` / `crl.apple.com`（证书吊销校验，`180.97.241.x`，超时会让 App 启动卡顿）、`www` / `support` / `store.apple.com`、`weather-data` / `gs-loc`。位置铁律：必须在**广告段之后**（`iadsdk.apple.com` 在 `category-ads-all` 与 `AdvertisingLite` 里，放前面会被本表放行），且 `apple-proxy.list` 排在更早的段落，那 31 条按账户地区走的服务（`mzstatic.com` / `apps.apple.com` / `music.apple.com` / `cdn-apple.com`）依旧胜出，美区 ID 的设计不受影响。`shadowrocket.ini` 走镜像表而非 `RULE-SET`（Surge 语法不认 `rule-providers`），所以 `rules/mirror/AppleCN.list` 由 `sync-mirror` 维护。
- **`fake-ip-filter` 里的 `rule-set:private`**：复用已声明的 `private` 规则集（742B，本来只给 `nameserver-policy` 的 `rule-set:private,cn` 用），加这一行**不产生任何新增下载**，却补上了手写清单缺的两类：96 条 `in-addr.arpa` / `ip6.arpa` 反向解析域（PTR 查询拿到 `198.18.x` 假地址毫无意义，某些 NAS 与监控工具会据此判定网络异常），以及 18 个真实设备域（`tplinkwifi.net` / `tplogin.cn` / `tendawifi.com` / `zte.home` / `my.router` / `router.ctc` / `hiwifi.com` / `phicomm.me` / `asusrouter.com` / `routerlogin.com` / `oasisauth.h3c.com` 等）。手写条目刻意保留：它们是 `private` 之外的补充（音乐 CDN、微信登录回环、NTP、广告过滤器自身），重复无害。
- **刻意不做测速站直连**：Ookla（`speedtest.net` / `ooklaserver.net`）与 `speed.cloudflare.com` 目前走代理，这是有意的 —— 用它们来测节点速度。想测家宽真实带宽时直接关代理即可，不需要为此加规则。
- `rules/steam-download.list` 是自维护表（2 条）：**Steam 下载直连、浏览走代理**。Steam 的域名分两类，本仓库的分工是「内容分发直连、商店社区代理」—— `mirror/SteamCN.list` 那 16 条（`steamcontent.com` / `cm.steampowered.com` / `steamusercontent.com` 与 `dl.steam.clngaa.com` 等国内加速域）走直连；`store.` / `api.` / `help.` / `login.steampowered.com` 与 `steamcommunity.com` 落在 `geolocation-!cn`，由大表送去代理。本表只补 `SteamCN.list` 漏掉的 2 个下载域：`content.steampowered.com`（用 `DOMAIN-SUFFIX` 覆盖 `cache1-hkg1.` 之类的实际下载主机）与 `content-origin.steampowered.com`（国内 DNS 解析到 Valve 香港 `103.28.54.146/137`，`1.1.1.1` 解析到美国 `162.254.195.4/5` —— 直连拿香港 IP 正是想要的结果）。位置紧随 `SteamCN.list`，必须在 `Global.list` / `RULE-SET,proxy` 之前，否则被 `steampowered.com` 抢走。
- `rules/steam-cdn-ip.list` 是自维护表（23 条 IP-CIDR，全部带 `no-resolve`）：**补域名规则拿不到的那一半连接**。Steam 下载 depot 时有一部分连接是拿 CM 服务器下发的 IP 直接建连、不做 DNS 查询，`DOMAIN` / `DOMAIN-SUFFIX` 规则一条都匹配不到，只能靠 `IP-CIDR` 兜。实测这 23 段在 Aethersailor/geoip 的 8296 段大陆 IPv4 库（等价 `geoip:cn`）与本仓库 `rules/` + `rules/mirror/` 下全部 1538 条 IPv4 `IP-CIDR` 规则里，命中数**均为 0**，确为缺口。段归属也说得通：`155.133.x` / `162.254.192.0/21` / `205.196.6.0/24` 是 Valve 自有 AS32590 的公告段，`103.10.124.0/23` 与 `103.28.54.0/24` 是它的亚太节点 —— 后者正好覆盖上一条里实测到的 `103.28.54.146/137`。⚠️ 前提是 Steam 账号商店区域为中国(CN)：外区账号 CM 下发欧美节点 IP，本表命中率会下降（不出错，只是不生效）。不影响商店/社区走代理 —— 域名规则的匹配位置更早。位置紧随 `steam-download.list`，必须在 `RULE-SET,cnip` 与 FINAL 之前。数据来源 Aethersailor 的 `rule/Steam_CDN.list`（原始出处 dogfight360.com）；该表另有的 3 条域名规则本仓库已由 `mirror/SteamCN.list` 与 `gamescn` 覆盖，故只取 IP 段。
- `rules/mirror-cdn-direct.list` 是自维护表（17 条）：**GitHub / Docker / HuggingFace 国内加速站直连**。这些域名是国内志愿者搭的反向代理，服务器多在国内或香港，但域名全是 `.com` / `.top` / `.cc` / `.live` 之类境外后缀 —— `geosite:cn` 不收（不是 `.cn` 也不在大陆域名白名单里），`geolocation-!cn` 也不收（不是被墙站点），两张清单都不落，于是一路落到 FINAL 走代理组。结果是「用机场流量去访问国内加速站，再由它去拉 GitHub」，绕一圈比直接走代理拉 GitHub 更慢，还白烧流量。实测本仓库全部表对这 17 条的覆盖数为 0。**已剔除、勿加回**：`ghp.ci` / `ghproxy.cfd` / `github.store` / `dockerpull.pw` / `dhub.kubesre.xyz` 五个 2026-08-14 用阿里 DoH 查 A 记录全部 `NXDOMAIN`（站点已下线）；`github.site` 解析到 `221.228.32.13`，正是 `pcdn-reject.list` 里已拉黑的运营商 DNS 劫持地址，一边拉黑 IP 一边放行域名是自相矛盾。与 `rules/docker.list`（Docker 官方源走代理）不冲突：那张表点名的是 `docker.io` / `registry-1.docker.io` 官方域，本表全是第三方镜像域。⚠️ 这类公益镜像寿命短，半年内失效属常态；域名失效只是规则匹配不到、不会造成故障，发现死域名删掉即可，不必急着找替代。线索来源 Aethersailor 的 `Custom_Direct.list` —— 该表 699 条里有 189 条未被我们覆盖，但除这批镜像站外全是 Telegram 群友提交的私人小站（个人博客、小程序、IPTV 源、`.top`/`.xyz` 域），对本仓库无价值。
- **`DST-PORT,853` 内联在 8 份 ini 的隐私段最前**：853 是 DoT（DNS-over-TLS）与 DoQ（DNS-over-QUIC）的固定端口。客户端（浏览器、智能电视、手机系统）一旦用它自己发 DNS，就绕过了路由器的 dnsmasq 与 OpenClash 劫持 —— 这是 DNS 泄漏的典型路径。堵死 853 后这类客户端会回落到 UDP/TCP 53，重新被接管。零闪存成本，不影响 base 自己用的 DoH（走 443），与 `mirror/BlockHttpDNS.list`（拦 httpDNS 域名）互补；加入前已 grep 确认 8 份配置此前**没有**任何 853 规则。❗ 副作用：若有设备必须用 DoT（如自建 AdGuard Home 听 853），把该行注释掉即可。线索来源 Aethersailor 的 `Block_Encrypted_DNS` 覆写模块 —— 但该模块的另外两条（`Encrypted_DNS_Domain.mrs` 5178 条 + `Encrypted_DNS_IP.mrs` 1824 条，合计 41KB）**刻意否决**：它收录了 `alidns.com` / `doh.pub` / `dns.google` / `dns.cloudflare.com` 与 `223.5.5.5` / `1.1.1.1` / `8.8.8.8`，正是本仓库 base 在用的 DoH 上游与 `hosts` 自举地址，直接引入会自我阻断，要用就得先加一整套白名单，得不偿失。
- `rules/leak-test.list` 的一条设计判据（33 条）：**检测站必须走代理，不能直连**。直连拿到的是真实国内出口 IP，检测页面会显示"未泄露"—— 因为它看到的就是本机 IP，无从对比；只有让检测站本身也走节点，页面显示的 IP 才等于节点 IP，此时若出现任何国内 IP 那才是真实泄露。所以这张表的语义不是"加速访问"，而是"建立可信的对照基准"。已知与社区规则的分歧：Aethersailor 把 `ifconfig.co` / `api.myip.com` 放进直连表，本仓库反向处理（2026-08-14 补入这两条，`myip.com` 用 `DOMAIN-SUFFIX` 一条覆盖 `api.` 与 `www.` 两个入口）。同批候选里 `natchecker.com` 刻意不取 —— 它依赖 STUN 探测，而本仓库已 REJECT 全部 STUN，加了也测不出东西。
- `rules/pcdn-reject.list` 是自维护表（8 条，绑 `🛑 广告拦截`；`basic.ini` 没有广告分组，那份挂 `🔒 隐私防护`）：拦的既不是广告也不是追踪，而是**视频站偷用你的上行带宽做内容分发**。国内平台的客户端内置 PCDN 模块，把你的机器变成边缘节点，上行被占满会拖垮全屋网络，还可能触发运营商的家宽异常判定。6 条 PCDN：`tianwenca.com`、`ietheivaicai.com`，两条 B 站回源域 `upos-sz-302kodo` / `upos-sz-302ppio.bilivideo.com`，以及 B 站 PCDN 调度总入口 `mcdn.bilivideo.com` / `mcdn.bilivideo.cn`。**这几条必须精确匹配且排在 `China.list` / `RULE-SET,cn` 之前**，因为父域 `bilivideo.com` 被 `China.list` 收为直连，晚一步规则就失效。`mcdn.*` 那两条是本仓库实测存在的真实漏洞而非冗余补充：`AdvertisingLite` 与 `geosite:category-ads-all` 里**都没有**任何 `bilivideo` 条目，只有 `mirror/AdRules.list` 有，而除 `sub-rules-adblock.ini` 外没有配置引用 AdRules —— 于是在其余 7 份配置里它一路走直连。实测 `mcdn.bilivideo.com` 解析到 `58.243.177.130-139`（江苏联通边缘节点），确认是 PCDN 调度而非普通点播 CDN。线索来自 `AIsouler/MyClash`（他用 `hosts` 映射 `0.0.0.0` 做黑洞）；这里用规则表而非 hosts 黑洞，是为了保留「把 `🛑 广告拦截` 一键切回 DIRECT」的能力。另 2 条是运营商 DNS 劫持返回地址 `175.6.223.15` / `221.228.32.13`（`mirror/Hijacking.list` 原本只有 2 条 IP 规则，这里给它补齐）。
- **微软大陆 CDN 直连（`mscn` / `mirror/MicrosoftCN.list`，190 条）+ `rules/bing-proxy.list`（10 条）配对使用**：来源是 `geosite:microsoft@cn`（mrs 仅 2.0KB）。需要它的原因是这 190 条里有 60 条落在 `geolocation-!cn`（父域 `microsoft.com` / `bing.com` / `office.net` / `windowsupdate.com` 都在里面），另有 10 条两张清单都不落，不点名就会被 `RULE-SET,proxy` / `Global.list` 抢走 —— 等于用机场流量下微软的东西：`download.windowsupdate.com` / `ctldl.windowsupdate.com`（Windows 更新与证书吊销列表）、`officecdn.microsoft.com` 与 `*.c2r.ts.cdn.office.net`（Office 点击即用安装与更新）、`storeedge.microsoft.com`（MS Store）、约 30 条 `*.download.prss.microsoft.com`（VS / MSDN / 批量授权下载门户）、`azchcdn[a-s].com` / `mcchcdn.com` / `mschcdn.com` / `21vbluecloud.*`（Azure 中国 CDN，这批两张清单都不收）。剩余 120 条是 `.cn` 域，本来就被 `RULE-SET,cn` 收为直连，属于把判据写明的冗余。**副作用与配对处理**：该表也收了 Bing 中国站与图片 CDN（`cn.bing.com` / `cn.bing.net` / `cn.mm.bing.net` / `th.bing.com` / `bing.com.cn` / `cn.windowssearch.com` / `ditu.live.com`），直连拿到的是国内审查过的搜索结果，与「用代理搜索」正相反 —— 所以新建 `rules/bing-proxy.list` 排在它**之前**把这些送回代理组。该表还收了 `r.bing.com`（Copilot 的图片与引用资源域），`bing-proxy.list` 末尾也点名了它：6 份配置里 AI 段在前、`ai-extra.list` 的 `DOMAIN,r.bing.com` 先命中；只有 `basic.ini` 段序相反，靠这条挡住 `mscn`。DNS 侧配套：这些域名全部被 `geosite:cn` 收录，故 base 的 `nameserver-policy` 用 `+.bing.com` / `+.bing.net` / `+.bing.com.cn` / `+.live.com` / `cn.windowssearch.com` 五条一次覆盖（判据同下面第 2 条：送代理的域名必须用境外 DoH）。与所有广告表逐条比对，命中数为 0，故位置不受广告段约束。
- **国内游戏平台直连（`gamescn` / `mirror/GamesCN.list`，38 条）**：来源是 `geosite:category-games@cn`（mrs 仅 585B）。我们的表缺 24 条，其中 4 条落在 `geolocation-!cn`、必须点名才不会被送去代理：`steamserver.net` 与 `steamusercontent.com`（Steam 联机与创意工坊内容）、`alibaba.cdn.steampipe.steamcontent.com`（Steam 中国阿里云下载节点）、`uplaypc-s-ubisoft.cdn.ubi.com`（育碧国内下载 CDN，父域 `ubi.com` 在 `Global.list` 里）。另有 3 条两张清单都不落：`wmsjsteam.com` / `st.dl.pinyuncloud.com` / `steamchina.com`。其余是任天堂中国 10 条、英雄联盟中国 4 条、`xboxlive.cn`、`yostar.cn` 等，靠 `geosite:cn` 的 TLD 级规则 `+.cn` 也能直连。位置必须在 `RULE-SET,proxy` / `Global.list` 之前；与广告表零冲突。
- **`base` 的 `dns.direct-nameserver`（两条国内 DoH）**：mihomo 原生键，给**直连出站**专用的解析器。源码依据：`dns/resolver.go` 第 615-625 行为它建独立 `Resolver`，`adapter/outbound/direct.go` 第 29 / 53-54 行让 DIRECT 出站只用它。为什么必须有 —— 逐表核对后发现直连各表里有 **40 个域名不在 `geosite:cn` 清单内**（汇丰系 22 条、`riskcontrol-direct` 5 条、`snssdk.com`、`content.steampowered.com`、`nasa.gov`、`checkip.synology.com` 等），没有本键时它们全部落到境外 DoH 兜底：慢，且可能拿到海外 CDN 的 IP。附带收益是直连解析不再经规则引擎，抵掉一部分 `respect-rules: true` 的开销。**刻意不写上游模板里的 `system`** —— 软路由链路是 dnsmasq → mihomo，写 `system` 会造成 dnsmasq → mihomo → system → dnsmasq 环路（OpenClash 的 DNS Loop Check，`yml_change.sh` 第 739-770 行，也会把它剔掉并打 TIP 日志）。也**刻意不开 `direct-nameserver-follow-policy`**（默认 false）：本键的意义就是绕开 `nameserver-policy` 直接用国内 DoH。OpenClash 侧安全：`yml_change.sh` 第 621-630 行仅在「自定义上游 DNS」开启时用 `concat` 追加，本仓库要求该开关关闭，所以这两条原样保留。
- **`base` 的 `hosts` 与 `ntp` 两段**：`hosts` 里四条是 DoH 服务器自身的 IP（`dns.alidns.com` / `doh.pub` / `dns.cloudflare.com` / `dns.google`），用来避免「要解析 DoH 域名却还没有可用解析器」的冷启动窗口。⚠️ **2026-08-14 复核：其中只有 `doh.pub` 这一条当前真正生效** —— 本仓库的 `nameserver` / `proxy-server-nameserver` / `direct-nameserver` 除它之外全部写成IP 形式的 DoH URL（`https://223.5.5.5/` / `https://1.1.1.1/` / `https://8.8.8.8/`），IP 形式本身不产生 DNS 查询，那三条 hosts 永远不会被命中。**刻意保留而不删**：预留将来若改用域名形式的 DoH 时生效（例如把 `nameserver` 换成 `https://dns.google/dns-query`，那一刻这三条立即起作用，届时不必重新去查 IP）；hosts 是内存里的小 map，未命中的条目不参与任何查询路径，零成本。第五条 `services.googleapis.cn: [services.googleapis.com]` 是**域名改写**（`dns/middleware.go` 第 39-52 行：目标是域名时会重写 Question、合成一条 CNAME 再继续解析），那个国内镜像域早已半死（实测只回 `180.163.151.162` 且常超时），改写后由规则送去代理才可用；**配套已在 `nameserver-policy` 里为改写后的 `services.googleapis.com` 点名境外 DoH** ——改写后的域名会重新过一遍 policy，虽然 `googleapis.com` 不在 `geosite:cn` 里、不点名也会落到境外 DoH，但显式写出来既固化判据（实测境外 DoH 对 `.com` 版本回 `172.217.11x.4` 一组正常地址），也能挡住将来有人误加 `+.googleapis.com` 国内 DoH 条目。`use-hosts` / `use-system-hosts` 刻意不写 —— `config/config.go` 第 504-505 行默认已是 true。`ntp` 段用 `ntp.aliyun.com`（实测 `203.107.6.88`）替面板默认的 `time.apple.com`，并写死 `write-to-system: false`（软路由自有 NTP 客户端，不该让 mihomo 改系统时间）；OpenClash 会无条件把 `ntp.enable` 设为 true（`yml_change.sh` 第 543 行），但 `server` / `port` / `interval` / `write-to-system` 是「仅当未设置时才写」（544-547 行），所以这里写死的值在路由器上同样生效。
- **`sync-mirror.py` 会停用上游的通配符域名规则**：`DOMAIN` 与 `DOMAIN-SUFFIX` 都**不支持** `*`，mihomo 加载到这种行会报错并跳过。`normalize_classical()` 现在把这类行改写成注释（形如 `# [sync-mirror] 已停用：… 原文 -> …`），既消掉内核报错，又留下原文供日后核对上游是否修正。已知实例：ACL4SSR 的 `UnBan.list` 里 `DOMAIN-SUFFIX,*.tokenplus.app`（该表有效规则因此从 52 条变 51 条）。**刻意不替上游猜意图改成 `DOMAIN-SUFFIX,tokenplus.app`** —— 后缀匹配天然覆盖所有子域，自动「修正」等于擅自扩大匹配面。全仓库 3000+ 条规则里目前仅此一处非法语法。
- **NVIDIA 驱动下载两条内联在 `custom-direct.list`**：`cn.download.nvidia.com` 与 `international-gfe.download.nvidia.com`。父域 `nvidia.com` 在 `Global.list` 与 `geolocation-!cn` 里都走代理，而驱动包动辄 700MB —— 走机场纯属烧流量，这两个源国内直连很快（后者实测 CNAME 到 Akamai 的 `a1285.d.akamai.net` → `23.220.70.100/110`）。用 `DOMAIN` 精确匹配而非后缀：`nvidia.com` 下有 10 条遥测子域在广告表里（`telemetry.gfe` / `events.gfe` / `metrics` / `smetrics` / `stt` / `tt.nvidia.com` 等），而 `custom-direct.list` 排在广告段之前，写后缀会把它们一起放行。`geforce.cn` / `nvidia.cn` 等 `.cn` 域已由 `+.cn` 覆盖，不必列入；刻意不引入 `geosite:nvidia@cn`（114B / 4 条，3 条被 `+.cn` 覆盖，剩一条就是上面第一条）。
- **`immortalwrt.org` 内联在 `custom-direct.list`**：ImmortalWrt 的官网与 opkg 软件源域名（`downloads.immortalwrt.org` 实测解析到 `209.209.8.244`）。它在 `geosite:cn` 与 `geolocation-!cn` 两张清单里都不落，之前一路落到 FINAL 走代理 —— 而路由器自己 `opkg update` / 刷固件时走机场既慢又可能因节点变动中断，国内有可用镜像，直连更稳。线索来源 Aethersailor 的 `Custom_Direct.list`。同批「隧道/固件/工具」候选里刻意不取：`cftunnel.com`（apex 无 A 记录，且同类需求已由 `tunnel-direct.list` 的 `DST-PORT,7844` + 两段锚点 IP 覆盖）、`m-team.io`（DoH 查询 SERVFAIL，且 `custom-direct.list` 已有 `m-team.cc`）、`easytier.top` / `day.app` / Server酱三条（`ftqq.com` / `sct.ftqq.com` / `ft07.com`）—— 你不使用这些服务，不塞无谓规则。
- `rules/stun.list` 新增 `stun.smartgslb.com`：这是本仓库防泄露此前唯一的空白点 —— 它既不在那 8 条 `DST-PORT` 规则的覆盖范围内（走非标端口时一条都命中不了），也不在 `mirror/STUN.list` 的 366 条域名里，更不在任何广告表。实测解析到 `139.224.233.67`（阿里云上海），是国内 CDN 厂商自建的 STUN 服务。刻意放在 `stun.list` 而不是 `pcdn-reject.list`：它属于 WebRTC 防泄露，要跟着 `🔒 隐私防护` 分组走 —— 那个分组能在视频会议异常时整体切到 DIRECT 或节点，放进广告组就失去这个开关。`shadowrocket.ini` 另有一条内联（Surge 的 `RULE-SET` 对单域名规则可用，但与其余 STUN 条目保持同一段更好读）。
- `base` 的 `dns.nameserver-policy` 里有一组走**境外 DoH** 的域名条目，判据是「该域名同时落在 `geosite:cn`，但我们的规则又把它送去代理」。这类域名若被末位的 `rule-set:private,cn` 抢先命中，就会用国内 DoH 解析一个走代理的域名，等于 DNS 泄露。目前 16 条：泄露检测站 2 条、`mzstatic.com`、`yxzq.com` / `web3gate.io` / `futu.cn`、`bloomberg.cn` / `lightnovel.cn`、字节系境外接口 3 条、微软 Bing / Live 全族 5 条（`+.bing.com` / `+.bing.net` / `+.bing.com.cn` / `+.live.com` / `cn.windowssearch.com`）。Bing 这组刻意用父域通配而非逐条点名，判据是本仓库**没有任何** `bing.com` / `bing.net` / `live.com` 子域走直连 —— `www.bing.com` 与 `r.bing.com` 在 `ai-extra.list` 走 AI 组，`cn.bing.com` / `th.bing.com` 等在 `bing-proxy.list` 走代理组，其余由 `Global.list` 送出去。**往任何代理组绑定的表里加域名时，若它也在 `geosite:cn`，记得来这里补一条**；走直连的（如 `lf3-static.bytednsdoc.com`）刻意不列入。
- 上面那条判据有个容易忽略的坑：`geosite:cn` 里有一条 **TLD 级规则 `+.cn`**，所以**任何 `.cn` 结尾的域名只要送去代理，都必须来 `nameserver-policy` 补一条境外 DoH**，不能只看它是否被明确收录。全仓库现有 5 个这样的域名，逐个查过 A 记录：`bloomberg.cn` / `lightnovel.cn`（`custom-proxy.list`）、`futu.cn`（`finance-proxy.list`，解析到腾讯云 `111.230.120.89`）、`bing.com.cn`（`bing-proxy.list`）都已补上；同表的 `futubull.cn` 与 `ai-extra.list` 的 `anthropic.com.cn` 当前**无 A 记录**（只有 SOA），无需补，将来若启用要记得回来加。

> ⚠️ **编辑本仓库时的编码注意事项（给未来的 agent 和我自己）**
>
> 所有文件都是**无 BOM 的 UTF-8**，配置里大量使用中文与 emoji（分组名如 `🌍 国外网站`、`🚀 遵纪守法小组`）。这些字符一旦损坏，`ruleset=` 的分组名就对不上 `custom_proxy_group=`，subconverter 会静默生成错误配置。已经踩过的坑与规避方式：
>
> 1. **不要用 PowerShell 管道把含非 ASCII 的脚本喂给解释器**（`$code = @'...'@ | python -` 这种写法）。管道会按当前代码页（cp936/cp1252）转码，中文和 emoji 会变成 `?`。正确做法：先把脚本写成 `_tmp/xxx.py` 文件，再 `python _tmp/xxx.py` 运行。
> 2. **优先用 `apply_patch` 直接改文件**，它按 UTF-8 处理，不经过 shell 转码。只有批量机械替换才写临时脚本。
> 3. 临时脚本里若要输出中文，先设 `$env:PYTHONUTF8="1"`（或 `PYTHONIOENCODING=utf-8`），否则 Windows 默认 cp1252 编码会在 `print` 时抛 `UnicodeEncodeError`。更稳的做法是只打印 ASCII 和 `.encode("utf-8")` 后的字节。
> 4. 用脚本读写文件时**统一 `open(..., "rb")` / `"wb"` 处理字节**，或显式 `encoding="utf-8", newline=""`。不指定 `newline` 会让 Python 按平台改写行尾，在 `core.autocrlf=true` 的环境下制造出混合 CRLF/LF 的脏文件。
> 5. `scripts/sync-mirror.ps1` 是**唯一必须带 UTF-8 BOM** 的文件。Windows PowerShell 5.1 只有见到 BOM 才把 `.ps1` 当 UTF-8 读，否则按系统 ANSI 代码页解码，脚本里的中文注释和字符串会直接乱码。其余所有文件都是无 BOM UTF-8。
> 6. 行尾由仓库根目录的 `.gitattributes` 强制统一为 LF（`* text=auto eol=lf`）。别手动改回 CRLF，也别依赖各人的 `core.autocrlf`——混合行尾会让 diff 变成整文件重写，把真实改动埋掉。
> 7. **改完务必跑一遍自检**：`python scripts/check-encoding.py`（Windows 上想看中文报告先设 `$env:PYTHONUTF8="1"`）。它会检查 UTF-8 合法性、BOM、替换字符、连续半角问号、LF 行尾与文件末尾换行，并逐条核对每个 `ruleset=` 的分组名在同文件的 `custom_proxy_group=` 里有定义、引用的 `rules/` 文件在仓库里真实存在。退出码非 0 就说明有问题，不要 push。
> 8. **`ruleset=` 行数是有上限的，加规则时留意自检里的 WARNINGS**。subconverter 的 `max_allowed_rulesets` 默认 64，超限会**静默丢弃整份远程配置**（详见上面「使用方法」里那段说明）。自检脚本按 60 提醒、64 硬线：本仓库目标后端已设 `0`，所以超限只报 warning（脚本里 `BACKEND_RULESET_LIMIT_LIFTED = True`）；换后端或容器被重建后请改成 `False`，或临时跑 `python scripts/check-encoding.py --strict-ruleset` 当错误处理。想压行数的办法是把内联条目合并进 `.list`（如 11 条 `DST-PORT` 合成一张表能省 10 行），代价是多一次 HTTP 拉取。

### Tailscale 分流

`rules/tunnel-direct.list` 保留 Tailscale 的 `SRC-PORT,41641` WireGuard 规则，并增加 `DOMAIN-SUFFIX,tailscale.com` 与 `DOMAIN-SUFFIX,tailscale.io`，覆盖控制面、登录、日志与动态 DERP 主机名。规则参考 [Aethersailor/Custom_OpenClash_Rules](https://github.com/Aethersailor/Custom_OpenClash_Rules) 的 `Custom_Direct.list`；使用后缀规则而不维护逐个 DERP 主机名，避免静态节点清单过期。`base/clash_base.yml` 同时把这两个后缀加入 `fake-ip-filter`，让 DNS 返回真实地址。Fake-IP 排除处理 DNS 映射，DIRECT 规则处理流量出口；两者作用不同。所有现有订阅配置已引用 `tunnel-direct.list`，无需再加新 ruleset 引用。

## 致谢

社区规则来自 blackmatrix7、LM-Firefly、Loyalsoldier、ACL4SSR、Accademia、cmliu、[VPSDance/ai-proxy-rules](https://github.com/VPSDance/ai-proxy-rules)（AI 分流）等，完整来源见 rules/mirror/MANIFEST.txt。
