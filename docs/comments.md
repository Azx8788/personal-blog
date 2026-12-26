# 评论区（giscus）

## 为什么是 giscus

| 方案 | 匿名只读 | 评论者登录 | 需要数据库 | 结论 |
| --- | --- | --- | --- | --- |
| **giscus** | ✅ 只读不需要登录 | GitHub | 否（存 Discussions） | 采用 |
| utterances | ✅ | GitHub | 否 | 2022 年后基本停更 |
| Disqus | ✅ | Disqus 账号 | 否 | 有广告/追踪 |
| Remark42 / Isso / Comentario | ✅ | 自建账号体系 | **是** | 与「不引入数据库」冲突 |

## 现在的配置

- 仓库：`Azx8788/personal-blog`，已开启 Discussions
- 分类：`Announcements`（只有维护者能新建讨论，防止他人抢占页面映射）
- 映射：`pathname`，每篇文章对应一个 discussion
- 主题：跟随站点深浅色（`prefered_color_scheme` 起步，切换时用 postMessage 同步）

## 角色与权限

| 角色 | 能做什么 | 靠什么实现 |
| --- | --- | --- |
| 匿名访客 | 阅读评论 | 直接读 Discussions |
| 普通用户（GitHub 登录） | 发评论、回复、表情回应 | giscus app 授权 |
| 管理员（仓库 owner） | 隐藏/删除评论、锁定讨论（= 关闭该文评论）、编辑文章、置顶/隐藏文章 | GitHub 界面 + 仓库文件 |

## 文章级开关

在 front matter 里：

```yaml
---
title: "某篇文章"
comments: false   # 关闭这篇文章的评论
pin: true         # 在首页置顶
hidden: true      # 从列表、归档、搜索、RSS 里隐藏（链接仍可直接访问）
---
```

## 还需要做的一步

giscus app 必须安装到仓库，否则评论区会提示安装：

<https://github.com/apps/giscus/installations/new> → 只选 `personal-blog`。

装完后刷新任意文章页即可看到评论区。
