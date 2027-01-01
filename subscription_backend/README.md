# CFOpt Subscription Backend

管理页 `/admin` 配置动态订阅，`/admin/custom` 管理 CDN 出口和独立节点。手机上点左上角展开菜单。点击眼睛图标查看完整链接，复制按钮始终复制原地址。节点折叠后仍参与保存，移除需要确认并保存才生效。批量导入支持 VLESS 和 VMess，每行一条。顶部保存会先校验配置，失败时保留编辑内容。高级 JSON 和普通表单分开提交。手动复测使用已保存的出口。

自建订阅可接入 [OpenWrt 直连候选更新](../docs/custom-feed-refresh.md)。新候选到达后，后台重新测试每个出口。在自建订阅的「生成验证」中可以查看各来源的候选数、最后成功更新时间和同步异常。直连筛选的机房和延迟与最终出口、代理链路延迟分别统计。

为 Mihomo/Clash 生成动态 VLESS 订阅的轻量后端。它可以：

- 从一个或多个 CFOpt CSV 选择入口 IP；
- 根据请求者运营商和地区选择 CSV；
- 根据 Cloudflare UsagePanel 用量动态分配多个 Host；
- 从远程 subconverter INI 编译规则和策略组；
- 从 `proxyip-best.txt` 生成国家 ProxyIP 链式节点；
- 在可视化后台管理配置和订阅文件名。
- EdgeTunnel 订阅可开启“随机 WS 路径”：每次生成时为每个节点增加 1～3 段随机目录，保留原路径、ProxyIP 和查询参数；自建节点始终保留配置的固定 Path。
- 自建订阅合并所有地区 CSV 和 CleanIP、VVHan 公共 Anycast 候选，按 IP 和端口去重。每个出口单独选择 10 个 IP 入口（00 到 09，优先保留 2 个两轮均成功的 Peak 入口，其余按实测延迟竞争，正常情况下最多 5 个 Peak 入口）和最多 5 个域名入口（域名-00 到 04）。域名候选来自 CFOpt 测速 CSV 和可选的本地实测候选文件 custom-domain-candidates.json，独立复测并排名。候选不足时，从可配置的公共域名列表轮换抽样补充，并保留最近实测成功的域名。例如基础名 edge-jp 会生成 🇯🇵JP · edge-00，国旗表示出口。编号表示当前排名，更新订阅后同一编号可能换入口。
- 公共镜像内置校验 SHA256 的 Mihomo v1.19.35 linux/amd64 探测内核（[上游发行版及源码](https://github.com/MetaCubeX/mihomo/releases/tag/v1.19.35)）。如需使用自有内核，可将可信的 Linux Mihomo 可执行文件以只读卷挂载到容器内 /opt/mihomo-probe，设置环境变量 CFOPT_PROBE_BIN=/opt/mihomo-probe。内核仅在容器回环地址运行独立控制器。每个出口测试最多 128 个 CSV 候选，以及最多 40 个 VVHan 和 32 个 CleanIP IPv4（去重）；CSV 下载速度达标者优先入围。通过真实 VLESS 链路两次请求 https://www.gstatic.com/generate_204，单次超时 5 秒。优先两轮成功，再按平均延迟和最慢一次延迟的均值升序排列。北京时间 19 点至午夜约每 15 分钟复测，其他时间约一小时。少于 10 个有效入口时保留上次结果，超过两小时或没有内核时按 CSV 选点。管理页可展开查看两轮数据，也可手动复测已保存的出口。若容器访问公开 API 不稳定，可在 NAS 宿主机每 10 分钟执行 `sh refresh-public-feeds.sh /path/to/data`，容器优先使用 15 分钟内的缓存；接口失败后最多使用两小时。
- 普通订阅可设置 `CFOPT_SUB_MIN_MBPS`（单位 MB/s，默认 0）。按来源和地区保留全部达标入口，未满 8 个时按下载速度从高到低补到 8 个，同速优先低丢包、低延迟。排除零速和无效测速值，无速度列的旧 CSV 仍可用。Peak 单独保留正速入口。管理页「生成与 Pool 验证」按运营商列出去重、过滤、复测补充和保留数。
- CSV 请求失败时最多沿用两小时内的快照。启用 `CFOPT_PROBE_BIN` 后，如果可用入口仍不足 8 个，从 24 小时内的上一版 CSV 选取达标、零丢包且本轮未出现的链式地区入口。后台用独立 Mihomo 实例（回环端口 19878）做两轮连通性测试，两轮均成功后才可在后续订阅中补入，结果缓存 1 小时。此测试不重新测量带宽。自建订阅原有探测端口为 19879。
- 域名基础权重 `hosts[].weight` 默认 1，范围 0.01–100。先按用量和共用账户情况调整，再乘以基础权重，最后在筛选与链式生成完成后分配 Host 和 SNI。无法取得用量时沿用基础权重。该设置只影响 NAS 生成的节点数量比例。
- 可在管理页填入 EdgeTunnel 的 `HK_PROXYIP_GOOD` 验证结果（JSON 数组或逗号分隔的 IP:端口）。从香港测速榜前 50 项中先匹配验证结果，再应用每国数量限制。无交集时回退测速榜。NAS 不读取 EdgeTunnel 私有 KV，也不在订阅请求中调用检测 Worker。
- 自建节点订阅沿用远程 INI 的域名/IP 分流规则，排除 Twitter、Steam、Discord 及其专用规则，但不复制国家 Pool 或 `url-test`。规则涉及的每个业务组均为手动 `select`，直接提供生成节点和 `DIRECT`；固定槽位名称不包含 IP、延迟或速度，CSV 更新不会因为改名而丢失 Clash 的组选择。
- 将 UsagePanel 请求次数通过 `Subscription-Userinfo` 映射到 Clash Party 的流量卡片；默认 1000 次代表 1 KB，所以 70 万次显示为 700 KB。该数值表示请求额度，不是真实网络流量。
- 新订阅链接使用 `/admin/sub/<token>/<ISP>/<style>` 路径式路由，以兼容只转发 `/admin*` 的反向代理；旧的 `/sub?token=...` 地址仍兼容。

## 镜像

GitHub Actions 在后台代码变化时执行回归测试并发布 linux/amd64 镜像：

```text
ghcr.io/guardskill/cfopt-sub:latest
ghcr.io/guardskill/cfopt-sub:sha-<commit>
```

`latest` 适合手动更新；生产环境建议使用 `sha-...` 标签锁定版本。

## NAS 部署

容器以 UID/GID 1000 非 root 用户运行，根文件系统只读。运行前需要准备 `data/`，其中的 `config.json` 和 `template.json` 属于私密运行数据，不应提交到 Git。

```sh
cd /vol1/1000/cfopt-sub
sudo docker compose -f compose.ghcr.yaml pull
sudo docker compose -f compose.ghcr.yaml up -d
sudo docker compose -f compose.ghcr.yaml ps
```

默认监听 `0.0.0.0:19090`。可按部署环境限定为 NAS 的 LAN 地址。复制 `.env.example` 为 `.env` 可修改绑定地址和端口。

登录 `/admin` 后可在左侧切换：

- “动态 EdgeTunnel”：原有 Host 用量、ProxyIP、按运营商 CSV 订阅；
- “自建节点订阅”：填写展示名称、出口国家或地区代码（例如 JP、HN）、UUID、TLS SNI、可选独立 WS Host 和 WebSocket Path，支持添加或移除多个出口，配置 CSV、速度阈值、规则地址和文件名，并复制单独的订阅地址。

基础节点原始 `server` 和 `port` 不需要填写，因为订阅生成时会由所选 CF 优选入口替换；TLS 出口域名、UUID 和 WS Path 保持基础节点配置。

升级镜像不会覆盖 `data/`。迁移到另一台设备时，先安全复制现有 `data/` 并保持目录仅管理员可读；不要公开其中的订阅 Token、节点 URI、UsagePanel Cookie 或代理认证。

## GHCR 可见性

`ghcr.io/guardskill/cfopt-sub` 当前为 Public，NAS 可以匿名拉取，不需要 GitHub PAT 或 `docker login`。镜像包含服务程序和公开的 Mihomo 探测内核，不包含 `data/`、密码、订阅 Token、节点 UUID、UsagePanel Cookie 或代理认证。

发布工作流只监听 `subscription_backend/server.py`、Dockerfile 和工作流自身。它不运行 CFOpt 测速脚本，也不修改 CSV、`proxyip-best.txt` 或现有测速工作流。

## 本地测试

```sh
python -m unittest discover -s subscription_backend -p test_server.py
```

## 安全边界

用量 API 和账户信息成功响应缓存 1 小时，失败后至少等待 5 分钟再尝试；并发请求共用刷新结果。缓存保存在服务进程内，重启会清空。无人请求订阅或管理验证时不会主动轮询。CSV 和规则缓存不受此设置影响。

`.dockerignore` 只允许 `server.py` 和 Dockerfile 进入镜像构建上下文；`.gitignore` 排除 `data/`、配置、访问凭据、生成订阅、备份和探测结果。公网部署时仍应使用 HTTPS，并为 `/admin` 增加额外访问控制。
