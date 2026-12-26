# server/

服务器侧的东西，不参与 Hugo 构建。

| 文件 | 用途 |
| --- | --- |
| `blog-oauth.py` | OAuth 中转服务：`/oauth/exchange`、`/oauth/refresh`，只监听 127.0.0.1:8790 |
| 配置 | `/root/.config/blog-oauth.env`（600，不被仓库跟踪） |
| 守护 | supervisor：`/etc/supervisor/conf.d/blog-oauth.conf` |
| 反代 | nginx：`location /oauth/ { proxy_pass http://127.0.0.1:8790; }` |

部署：

```bash
install -m 755 server/blog-oauth.py /usr/local/bin/blog-oauth.py
supervisorctl restart blog-oauth
```

接入步骤见 `docs/oauth-setup.md`。
