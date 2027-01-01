# 自建订阅候选更新

默认 BestCF 列表与 [cf-node-launcher 的入口域名](https://github.com/0xkaka/cf-node-launcher/blob/51fd9ed/sub_builder.py) 合并时按域名去重。常规测速保留自定义列表的配置，只在默认来源且启用 443 时补充域名。新域名与原有候选一起测试，不预留订阅名额。

## OpenWrt 直连采集

将 `scripts/openwrt/refresh_custom_feeds.py` 和 `scripts/launcher_domains.txt` 放在同一目录。用现有的直连网络运行采集程序。以下命令使用 OpenWrt 默认网页根目录。

```sh
flock -n /tmp/cfopt-feeds.lock ip netns exec cfopt python3 -B /opt/cfopt/refresh_custom_feeds.py produce /www
```

生成的 `cfopt-public-candidates.json` 包含公开候选 IP、域名、端口、机房、测量延迟和采集时间。现有 Web 服务的访问者能读到文件，建议只在内网使用。不要在此目录存放订阅配置、凭据或自建节点资料。

- 每 10 分钟获取 CleanIP 和 VVHan。空响应、无有效地址或 VVHan 的时间戳超过 2 小时，均不覆盖上次有效结果。
- 约每 3 小时轮换一批 BestCF 域名和 IP，复测上轮入围者。使用 Cloudflare 的测速站点验证 TLS 和机房，最多下发 30 个 IP 和 22 个域名。IP 少于 10 个或域名少于 5 个时分别保留旧列表。直连测量用于初筛，实际排名由 NAS 的 Mihomo 决定。
- 采集程序只写候选文件，不改测速 CSV、ProxyIP 或路由模板。

## NAS 同步

从可信的路由器管理通道取得 HTTPS 证书的 SHA-256 指纹，使用 DER 格式证书计算，传入不带冒号的小写十六进制值。证书更换后，重新核对并更新指纹。

```sh
python3 refresh_custom_feeds.py consume "$ROUTER_HOST" "$CERT_SHA256" "$DATA_DIR"
```

同步任务每 10 分钟运行一次，建议比采集任务晚 3 分钟。它在发起 GET 前检查证书指纹，拒绝过期响应，按来源独立更新文件。同步状态写入 `candidate-health.json`，其中 `generated` 是采集时间，`timestamps` 是各列表最后成功刷新的时间。检查时应关注后者，单独查看文件修改时间无法判断候选是否更新。

使用配套订阅后端时，新 IP 或域名文件会触发下一轮复测。正常时每小时复测一次，北京时间 19 点至午夜每 15 分钟复测一次。每个出口独立筛选 10 个 IP 和最多 5 个域名。自建直连节点不参加 CDN 排名。

## 成都电信 EdgeTunnel 入口复测

将 `route_quality.py` 与 `refresh_custom_feeds.py` 放在一起。路由器需要 Ruby、Python 3、Mihomo、已配置的直连网络命名空间和本机订阅文件。用实际的配置文件路径替换下例变量。

```sh
flock -n /tmp/cfopt-quality.lock ip netns exec cfopt python3 -B /opt/cfopt/route_quality.py "$CFOPT_WS_PROFILE"
```

建议在北京时间 17 至 23 点每小时执行一次，其他时段每三小时一次。任务从当前订阅、上轮结果、测速 CSV 和已有候选源中选取最多 512 个入口，检查 TLS、WebSocket 101 和 CF-Ray 机房。独立 Mihomo 通过普通 VLESS 节点请求 `https://www.gstatic.com/generate_204` 三次，单次超时 5.2 秒。三次均成功后以中位数和最慢一次的均值排序。这个测试不包含指定 ProxyIP 的额外路径，也不代表下载速度。

采集程序仅把入口 IP、端口、地区和延迟写入公开列表的 `route_quality` 字段。NAS 同步为 `route-quality.json`。仅 CTC_CD 在生成新订阅时读取六小时内的结果。Peak 从多个地区取最多十条，并保留各自的地区分组。过期或样本不足时沿用原有订阅逻辑。客户端需要更新订阅才能获取新排名。
