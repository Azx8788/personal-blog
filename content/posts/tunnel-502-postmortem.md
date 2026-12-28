---
title: "半夜自己挂掉又自己恢复的网站：一次 502 排障记录"
date: 2026-12-28T23:40:00+08:00
tags: ["排障", "Cloudflare", "网络"]
categories: ["网络"]
description: "两个域名同时 502、几分钟后自愈，查下来是两种不同的故障：一次是进程全没了，几次是隧道连接掉线。"
---

周末收到几封监控邮件：主站和博客在几个时间点同时打不开，过一会儿又自己好了。更早还有一次，页面直接报 Cloudflare 1033，持续了十五分钟。

这套站点的链路很简单：

```
访客 → Cloudflare → Tunnel → nginx → 静态文件
```

两个域名共用同一个 nginx，也共用同一个隧道。所以两个站同时挂，范围基本就缩小到了它们共用的地方。但“同时挂、同时好”只能说明不是两个站各自的问题，真正的原因还得看日志。

最后一共查出两种完全不同的故障。

## 一共有四波

按北京时间算：

- **12 月 27 日 19:09**：两个域名同时不可用，Cloudflare 报 1033，19:24 恢复，约 15 分钟。
- **12 月 28 日 01:49**：502，约 1 分钟后恢复。
- **12 月 28 日 02:13**：502，2–3 分钟后恢复。
- **12 月 28 日 02:26**：502，1–2 分钟后恢复。

两个域名每次都在几秒内同时报警，又前后脚恢复。唯一对得上的日志是：nginx 的访问日志里没有 502，说明请求要么没到 nginx，要么源站是正常响应的。

## 第一波：进程全没了

19:21 左右连上服务器，先看服务状态：

```text
$ supervisorctl status
unix:///var/run/supervisor.sock no such file
```

再用 `pgrep` 找 nginx、cloudflared、supervisord，一个都没有。

文件都在，SSH 也正常，但所有服务进程都没了。原因不复杂：这台服务器跑在 Altare 的 sandbox 里，环境没有 systemd，容器被停止或重启后，里面的进程会全部清空，而且不会自动启动任何东西。

也就是说，这一波不是网络抖动，也不是配置坏了，而是网站根本没有进程在提供服务。手动把 `supervisord` 拉起来，nginx、cloudflared 和 OAuth 服务一起恢复，19:24 两个域名重新可访问。

顺便确认了为什么无法从系统日志判断是不是“正常关机”：这个环境里没有 systemd，也没有 `journalctl`，Supervisor 自己的日志也没有退出记录，只能从“进程全无、文件完好”反推是容器层面的停止或重启。

但第一波解释不了后面三次。从 19:24 重新启动之后，`supervisord.log` 里没有任何重启记录，三个进程的 PID 一直没变过。

## 后三波：进程活着，隧道连接断了

既然进程没重启，就去看 `cloudflared` 自己的日志。凌晨 01:49、02:13、02:26 前后，都是同一组错误：

```text
WRN Serve tunnel error error="accept stream listener error:
    failed to accept QUIC stream: timeout: no recent network activity"
ERR Failed to dial a quic connection error="failed to dial to edge with quic:
    timeout: handshake did not complete in time"
ERR Failed to refresh DNS local resolver error="lookup ...: i/o timeout"
```

意思很明确：`cloudflared` 进程还活着，但它和 Cloudflare 边缘之间的 QUIC 连接失效了；重连时 QUIC 握手也一直超时，反复重试后才重新注册成功。

Cloudflare 的排障文档对这类日志的解释是：主机到 Cloudflare 边缘的 UDP 7844 出站被丢包或阻断。QUIC 跑在 UDP 上，而这台服务器又在共享节点的 NAT 后面，UDP 路径的稳定性比 TCP 差得多。

顺手排除了其他几个可能：

- **不是 nginx 的问题**：这几次的 nginx error log 没有异常，访问日志里也没有 502。
- **不是内存不够**：cgroup 的 `oom_kill` 是 0，实际内存占用常驻几十 MB。
- **不是 cloudflared 崩溃**：日志里 `Starting tunnel` 只出现在手动重启时，告警期间进程没有换过。
- **不是配置改错**：配置错误会持续复现，不会 1–3 分钟自己恢复。
- **不是 Cloudflare 全球故障**：故障都发生在 connector 到边缘这一段，其他时间访问一直正常。

## 解决办法

### 1. 隧道改用 HTTP/2

`cloudflared` 支持两种传输协议：

- **QUIC**：默认协议，走 UDP 7844。
- **HTTP/2**：走 TCP 7844。

既然问题集中在 UDP 路径，索性固定用 HTTP/2。在 `/root/.cloudflared/config.yml` 加一行：

```yaml
protocol: http2
```

重启隧道后，四条连接全部显示 `protocol=http2`，之后一段时间日志里没有再出现连接错误。官方说 QUIC 性能更好，但对我们这种小站来说，稳定比那一点性能重要。

### 2. 隧道加 watchdog

协议换了，还是得防“进程活着但连接已经死了”的情况。`cloudflared` 会暴露 metrics，其中：

```text
cloudflared_tunnel_ha_connections
```

就是当前活跃的隧道连接数。写了一个小脚本，每 15 秒读一次本地 metrics；连续约 90 秒连接数为 0，就自动执行 `supervisorctl restart site-tunnel`，不用人上去手动重启。

### 3. 沙盒重启后自动拉起

既然容器重启后没有东西会自启，就加一层外部巡检：在博客仓库里新增 `keepalive.yml`，每 5 分钟通过 GitHub Actions 用已有的 SSH 密钥登录服务器，执行 `/root/start-site.sh`。

这个脚本是幂等的：

- `supervisord` 在跑，就跳过启动；
- 哪个服务缺了就补哪个；
- 最后本地请求两个域名，确认返回 200。

这样即使沙盒再次被停止或重启，最多几分钟内也会自动恢复，不需要人手动 SSH 上去。

### 4. 其他收尾

日志原来会被截断：再出问题时，旧日志可能已经被覆盖了。现在 Supervisor 和 cloudflared 的日志都改成 20MB × 5 份轮转，保证事后还能查到当时发生了什么。

## 最后

现在的链路没变，还是 Cloudflare → Tunnel → nginx → 静态文件，只是隧道固定成了 HTTP/2，另外多了 watchdog 和 GitHub Actions 定时巡检兜底。

这次最大的收获是：**同样的“两个域名同时 502”，可能是完全不同的原因。** 第一波是进程没了，得把服务拉起来；后三波是进程还在、隧道连接断了，得修传输协议。如果只看监控邮件，很容易当成同一个问题反复折腾。

监控只能告诉你“挂了”，具体为什么挂，还是得把不同层的日志按时间对齐再看。
