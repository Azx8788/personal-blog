---
title: "Cloudflare Tunnel 到底在干什么"
date: 2026-12-26T21:10:00+08:00
tags: ["网络", "Cloudflare"]
categories: ["网络"]
description: "不需要公网 IP、不需要开放端口，也能把本机服务挂到域名上。"
---

常见的建站方式是：服务器有公网 IP，防火墙放行 80/443，DNS 指过去。这套流程在云服务器上很自然，但在容器或者 NAT 后面就不成立了——你没有独立 IP，端口也不是想开就能开。

Cloudflare Tunnel 换了个方向：**不让外面进来，让里面出去**。

## 原理其实很简单

1. 服务器上跑一个 `cloudflared` 进程，它主动连到 Cloudflare 的边缘节点，保持一条长连接（QUIC）。
2. 同时给这个隧道配一条 DNS 记录，比如 `blog.example.com` 指向隧道 ID。
3. 有人访问这个域名，Cloudflare 边缘收到请求，顺着那条长连接把它推给 `cloudflared`。
4. `cloudflared` 再按配置把它转给本机的服务，比如 `http://127.0.0.1:8080`。

整个过程里，服务器没有监听任何对外端口，NAT 后面也能用，IP 变了也无所谓。

## 配置长什么样

```yaml
tunnel: 8788
credentials-file: /root/.cloudflared/<uuid>.json

ingress:
  - hostname: mxy8788.cc.cd
    service: http://127.0.0.1:8080
  - service: http_status:404
```

再加一条 DNS 记录：

```bash
cloudflared tunnel route dns 8788 mxy8788.cc.cd
```

证书是 Cloudflare 边缘签的，回源这一段走的是隧道内部，不用自己折腾 Let's Encrypt。

## 要注意的地方

- 隧道进程必须活着，否则域名直接报 530。所以要配守护进程。
- 一个端口可以挂多个站点，靠 `Host` 头区分——nginx 用 `server_name` 分流就行。
- 它解决的是"能不能访问"，不解决"服务器会不会挂"。机器关机了，隧道自然也没了。
