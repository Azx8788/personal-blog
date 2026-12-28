---
title: "半夜自己挂掉又自己恢复的网站：一次 502 排障记录"
date: 2026-12-28T23:40:00+08:00
tags: ["排障", "Cloudflare", "网络"]
categories: ["网络"]
description: "两域名同时 502、几分钟后自愈，最后查出来是两类完全不同的故障叠在一起。"
---

周末收到一串监控邮件：主站和博客在几个奇怪的时间点同时打不开，过一两分钟又自己好了。更早还有一次，直接报 Cloudflare 1033，持续了十五分钟。

一开始以为是 Cloudflare 又抽风，但把日志翻出来之后发现，这两件事其实完全不是同一个原因。

## 时间线

按北京时间算，一共四波：

| 时间 | 表现 | 恢复 |
| --- | --- | --- |
| 12-27 19:09 | 两个域名同时 1033 | 19:24 |
| 12-28 01:49 | 502，约 1 分钟 | 自愈 |
| 12-28 02:13 | 502，2–3 分钟 | 自愈 |
| 12-28 02:26 | 502，1–2 分钟 | 自愈 |

共同点很明显：两个域名在 2 秒内同时报警、先后恢复；nginx 的访问日志里**一条 502 都没有**。说明源站一直是好的，问题出在更前面一层。

## 第一波：进程全没了

19:20 左右登录服务器，`supervisorctl status` 报错连不上，`pgrep` 里 nginx、cloudflared 一个都没有。

文件都在，SSH 能连，但所有服务进程都没了。原因不复杂：这台服务器跑在 Altare 的沙盒里，沙盒没有 systemd，容器一停或一重启，里面的进程全部清空，而且**不会自动启动任何东西**。

所以这波不是网络问题，也不是系统正常关机——是服务根本没在跑。手动把 `supervisord` 拉起来之后，站点立刻恢复。

## 后面三波：进程活着，连接死了

凌晨那三次，`supervisord.log` 里干干净净：没有退出，没有重启，三个进程从 19:24 之后一直没换过 PID。

但 `cloudflared` 的日志里全是这些：

```text
WRN Serve tunnel error error="accept stream listener error:
    failed to accept QUIC stream: timeout: no recent network activity"
ERR Failed to dial a quic connection error="failed to dial to edge with quic:
    timeout: handshake did not complete in time"
ERR Failed to refresh DNS local resolver error="lookup ...: i/o timeout"
```

翻译一下：隧道进程还活着，但它和 Cloudflare 边缘之间的 **QUIC（UDP 7844）连接断了**，重新握手也一直超时，过了几分钟才重新注册上。

Cloudflare 官方排障文档写得很直接：看到这类 QUIC 超时，通常意味着**主机到 Cloudflare 的出站 UDP 在丢包或被拦**。UDP 没有连接状态，在共享节点的 NAT 后面，出问题比 TCP 隐蔽得多。

顺手排除了几个嫌疑：

- 不是 nginx 或源站挂了：本地、公网日志都正常。
- 不是内存不足：cgroup 的 `oom_kill` 是 0，常驻内存才几十 MB。
- 不是进程崩溃：日志里 `Starting tunnel` 只出现几次，对应手动重启。
- 也不是 Cloudflare 边缘故障：失败全部发生在 `cloudflared` 到边缘这一段。

## 修复

1. **把隧道协议从 QUIC 换成 HTTP/2**。HTTP/2 走 TCP 7844，虽然官方说 QUIC 性能更好，但在这种网络环境里，TCP 稳得多。改完四条连接全部 `protocol=http2`，日志立刻安静了。
2. **日志加轮转**。默认配置会把旧日志截断，故障发生后再查可能已经没了。改成 20MB × 5 份。
3. **给隧道加 watchdog**。`cloudflared` 自己会暴露 metrics，`cloudflared_tunnel_ha_connections` 就是当前活跃连接数。写了个十几行的脚本，每 15 秒查一次，连续 90 秒为 0 就重启隧道。进程活着但连接卡死的情况，以后能自己救回来。
4. **自动拉起**。既然沙盒重启后没东西会自启，就让 GitHub Actions 每 5 分钟 SSH 进来跑一遍幂等的启动脚本。服务都在就什么也不做，发现 `supervisord` 不在就拉起来。这样就算下次再被平台重启，最多几分钟也能恢复。

## 一点点感想

这次最有意思的地方是：**四个“同样的报错”，其实是两种完全不同的原因。**

如果只看监控邮件里的 502，很容易以为是同一件事反复发生，然后按一个方向去修——要么去折腾网络，要么去加守护进程。但把时间线和两套日志对齐之后，答案就很清楚了：19:09 是进程死了，凌晨三次是连接死了。

还有一点：监控看的是结果，日志才能看到原因。这次幸好 `supervisord.log` 和 `cloudflared` 的日志都还在，而且两个来源能互相印证。不然只能靠猜。

现在服务栈里多了一个 watchdog，GitHub 上多了一个每 5 分钟巡逻一次的 workflow。下次它再出问题——应该会出问题吧——至少我们有日志、有备选协议、也有自动恢复。
