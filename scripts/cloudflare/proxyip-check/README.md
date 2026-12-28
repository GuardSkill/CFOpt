# CFOpt 私有检测 Worker

`cfopt.mjs` 仅向已认证的 GET /check 请求开放上游检测逻辑。上游 [cmliu/CF-Workers-CheckProxyIP](https://github.com/cmliu/CF-Workers-CheckProxyIP/tree/a174663bef12dd071e103eacbeb9fe228ec79c00) 的两个出口探针仍依赖 ipv4.090227.xyz 和 ipv6.090227.xyz。

在此目录构建时，先取固定版本的上游文件并检查部署目标。检测 Worker 和 Pages 网关位于同一账号。原账号只管理 DNS。域名 cfopt-check.deepdns.dpdns.org 通过 DNS-only CNAME 指向 cfopt-check-gateway-497291093.pages.dev。网关通过 CHECKER 服务绑定访问 Worker。更新网关可在本目录执行 `npx wrangler pages deploy --config gateway.toml --branch main --no-bundle`。

```sh
curl -fSL https://raw.githubusercontent.com/cmliu/CF-Workers-CheckProxyIP/a174663bef12dd071e103eacbeb9fe228ec79c00/_worker.js -o _worker.js
npx wrangler deploy --dry-run
```

更新现有 Worker 使用 `npx wrangler deploy`，保留已有 Secret。首次部署须通过 Wrangler Secret 设置 `CFOPT_KEY`。未设置时所有检测均返回 401。请勿将密钥写进 URL、仓库或普通 Worker 变量。

Linux 运行器通过受限权限的配置文件指定以下变量。

- `PROXYIP_BEST_CHECKER_URL` 与 `PROXYIP_BEST_AUTH_URL` 均为 `https://cfopt-check.deepdns.dpdns.org/check`。
- `PROXYIP_BEST_AUTH_TOKEN` 与 Worker Secret 一致。
- `PROXYIP_BEST_BACKUP_CHECKER_URL` 可选。客户端只为与认证地址完全匹配的 HTTPS 请求附加密钥。

匿名访问 /check 应返回 401，其他路径返回 404。通过生成器检查每个地区的 recognized 和 selected 计数。
