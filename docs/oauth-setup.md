# GitHub App 接入（OAuth Web Flow）

写作用的是「用户授权 → 用户 token → Contents API 提交」，密钥不经过浏览器，也不进仓库。

## 1. 创建 GitHub App

打开 <https://github.com/settings/apps/new>，按下面填：

| 字段 | 值 |
| --- | --- |
| GitHub App name | 例如 `8788 blog writer`（全局唯一） |
| Homepage URL | `https://blog.mxy8788.cc.cd` |
| Callback URL | `https://blog.mxy8788.cc.cd/write/` |
| Request user authorization (OAuth) during installation | 勾选 |
| Expire user authorization tokens | 保持开启（2027-01-05 起强制） |
| Webhook | 关闭（不需要） |

Permissions：

- Repository permissions → **Contents: Read & write**
- Repository permissions → **Metadata: Read-only**（自动带上）

Where can this GitHub App be installed：选 **Only on this account**。

创建后记下 **Client ID**，再点 **Generate a new client secret** 拿到 secret。

## 2. 安装到仓库

App 页面 → **Install App** → 只勾选 `personal-blog`。

没安装的话，用户 token 只能读公开数据，写 `personal-blog` 会 404。

## 3. 填服务端凭据

服务器上编辑 `/root/.config/blog-oauth.env`：

```bash
GITHUB_CLIENT_ID=Iv23li...
GITHUB_CLIENT_SECRET=...
```

然后重启：

```bash
supervisorctl restart blog-oauth
curl -s https://blog.mxy8788.cc.cd/oauth/health
# {"ok": true, "configured": true, ...}
```

## 4. 流程

```
浏览器 → /write/ → 跳 GitHub 授权页
      ← ?code=&state=
浏览器 → POST /oauth/exchange {code}     （后端持有 secret）
      ← access_token + refresh_token + expires_in
浏览器 → Contents API 提交 Markdown
```

- token 存 `localStorage`，8 小时过期，用 `/oauth/refresh` 续期
- `state` 随机串防 CSRF，存在 `sessionStorage`
- 后端只监听 `127.0.0.1:8790`，由 nginx 反代 `/oauth/`，不单独开放端口

## 5. 关于 PKCE

GitHub 的 OAuth 文档没有 `code_challenge` 参数，传了可能被拒；这里用「服务端持有 secret + state 校验 + code 一次性」来保证安全，不做 PKCE。
