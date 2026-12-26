# 8788 的博客

Hugo 静态博客，部署在自己的服务器上，通过 Cloudflare Tunnel 对外。

线上地址：<https://blog.mxy8788.cc.cd>

## 结构

```
content/posts/     文章（Markdown + front matter）
layouts/           模板（自定义精简样式，配色与主页一致）
static/css/        样式
hugo.toml          站点配置
```

## 本地预览

需要 Hugo（0.123 以上）：

```bash
hugo server -D
```

## 构建与部署

```bash
hugo --minify --gc -d public
rsync -avz --delete public/ root@<服务器>:/var/www/blog/
```

服务器上 nginx 用 `server_name blog.mxy8788.cc.cd` 分流到 `/var/www/blog`，隧道把该域名回源到本机 8080。

## 写文章

```bash
hugo new content posts/标题.md
```

front matter 至少要有 `title`、`date`、`description`，`tags` 可选。

手机上也可以写：打开 <https://blog.mxy8788.cc.cd/write/>，粘贴一个只对 `personal-blog` 有 `Contents: Read and write` 权限的 fine-grained token，之后直接在页面里写、点发布即可（提交 → Actions 构建 → 约 1 分钟上线）。

## GitHub Actions

`.github/workflows/build.yml` 会在推送后自动构建，并把产物作为 artifact 上传。想让它顺便部署到服务器，把工作流里注释掉的 deploy 步骤打开，并在仓库 Secrets 里配置：

- `SSH_KEY`：部署私钥
- `SSH_HOST`：服务器地址
- `SSH_PORT`：SSH 端口（可选，默认 29213）
