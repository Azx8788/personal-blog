(() => {
  const root = document.documentElement;
  const KEY = "8788-theme";

  // 主题切换
  const btn = document.getElementById("theme-toggle");
  const sync = () => {
    if (!btn) return;
    btn.textContent = root.dataset.theme === "dark" ? "☀" : "☾";
    btn.setAttribute("aria-label", root.dataset.theme === "dark" ? "切换到浅色" : "切换到深色");
  };
  sync();
  if (btn) {
    btn.addEventListener("click", () => {
      const next = root.dataset.theme === "dark" ? "light" : "dark";
      root.dataset.theme = next;
      try { localStorage.setItem(KEY, next); } catch (_) {}
      sync();
    });
  }

  // 年份
  const year = document.getElementById("year");
  if (year) year.textContent = new Date().getFullYear();

  // 阅读进度
  const bar = document.getElementById("progress");
  if (bar) {
    const update = () => {
      const h = document.documentElement;
      const max = h.scrollHeight - h.clientHeight;
      bar.style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + "%";
    };
    addEventListener("scroll", update, { passive: true });
    addEventListener("resize", update);
    update();
  }

  // 代码复制
  document.querySelectorAll(".prose pre").forEach((pre) => {
    const copy = document.createElement("button");
    copy.type = "button";
    copy.className = "copy-btn";
    copy.textContent = "复制";
    copy.addEventListener("click", async () => {
      const code = pre.querySelector("code");
      const text = (code ? code.innerText : pre.innerText).replace(/\n$/, "");
      try {
        await navigator.clipboard.writeText(text);
        copy.textContent = "已复制";
      } catch (_) {
        copy.textContent = "复制失败";
      }
      setTimeout(() => { copy.textContent = "复制"; }, 1600);
    });
    pre.appendChild(copy);
  });

  // 目录当前项高亮
  const toc = document.querySelector(".toc-aside");
  if (toc) {
    const links = [...toc.querySelectorAll("a")].map((a) => {
      const id = decodeURIComponent(a.getAttribute("href").slice(1));
      return { a, el: document.getElementById(id) };
    }).filter((x) => x.el);
    if (links.length) {
      const mark = () => {
        let current = links[0];
        for (const item of links) {
          if (item.el.getBoundingClientRect().top <= 120) current = item;
        }
        links.forEach((x) => x.a.classList.toggle("is-current", x === current));
      };
      addEventListener("scroll", mark, { passive: true });
      mark();
    }
  }
})();
