(async () => {
  const input = document.getElementById("search-input");
  const status = document.getElementById("search-status");
  const list = document.getElementById("search-results");
  if (!input || !status || !list) return;

  let index = [];
  try {
    const res = await fetch("/index.json");
    if (!res.ok) throw new Error(res.status);
    index = await res.json();
  } catch (_) {
    status.textContent = "搜索索引加载失败，刷新试试。";
    return;
  }

  status.textContent = `共 ${index.length} 篇文章，输入关键词开始搜索`;

  const excerpt = (text, q) => {
    if (!text) return "";
    const i = text.toLowerCase().indexOf(q.toLowerCase());
    if (i < 0) return text.slice(0, 80) + "…";
    const start = Math.max(0, i - 30);
    return (start > 0 ? "…" : "") + text.slice(start, start + 90) + "…";
  };

  const search = (q) => {
    const terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) return [];
    return index
      .map((item) => {
        const title = item.title.toLowerCase();
        const desc = (item.desc || "").toLowerCase();
        const body = (item.body || "").toLowerCase();
        let score = 0;
        for (const t of terms) {
          if (title.includes(t)) score += 6;
          if (desc.includes(t)) score += 3;
          if (body.includes(t)) score += 1;
        }
        return { item, score };
      })
      .filter((x) => x.score > 0)
      .sort((a, b) => b.score - a.score || (a.item.date < b.item.date ? 1 : -1))
      .map((x) => x.item);
  };

  const render = (items, q) => {
    list.textContent = "";
    if (!q) {
      status.textContent = `共 ${index.length} 篇文章，输入关键词开始搜索`;
      return;
    }
    status.textContent = items.length ? `找到 ${items.length} 篇` : "没有找到匹配的文章";
    for (const item of items) {
      const article = document.createElement("article");
      article.className = "post-item";
      const a = document.createElement("a");
      a.className = "post-link";
      a.href = item.url;

      const time = document.createElement("time");
      time.textContent = item.date;
      const h2 = document.createElement("h2");
      h2.textContent = item.title;
      const p = document.createElement("p");
      p.textContent = item.desc || excerpt(item.body, q);

      a.append(time, h2, p);
      article.appendChild(a);
      list.appendChild(article);
    }
  };

  let timer;
  const run = () => {
    const q = input.value.trim();
    clearTimeout(timer);
    timer = setTimeout(() => render(q ? search(q) : [], q), 120);
  };
  input.addEventListener("input", run);

  const preset = new URLSearchParams(location.search).get("q");
  if (preset) {
    input.value = preset;
    run();
  }
})();
