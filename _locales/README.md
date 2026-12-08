# Privela 官网多语言

官网覆盖 App Store 1.5 的 10 种语言。英语首页与指南保留原本的 HTML 正文，其他语言的首页和三篇指南从本目录的 JSON 生成。支持、隐私政策和使用条款保留英文原文，入口标明语言。

修改翻译后运行 `python3 _tools/render_locales.py`。提交 JSON、输出的静态 HTML 和 sitemap。GitHub Pages 直接发布 HTML，不需要运行 Python。

| 验收场景 | 验证方法 |
| --- | --- |
| 页面和翻译数据一致，URL 不漂移 | `python3 _tools/render_locales.py --check` |
| 10 种语言和 4 类页面、双向 hreflang、同主题切换、站内链接与图片 | `PYTHONDONTWRITEBYTECODE=1 python3 _tools/check_locales.py` |
| 5 种屏宽的页面边界、首屏按钮、语言菜单开合及 Arabic RTL | `python3 _tools/check_localized_layout.py`，可用 `PRIVELA_CHROME` 覆盖 Chrome 路径 |
| 上线后页面、sitemap 和资源返回 HTTP 200 | 为 `check_locales.py` 增加 `--base https://calculatorone.debug-anywhere.com` |
| 门店地区可用性 | 用 Apple Lookup API 核对对应地区。简中页面保留地区提示，并链接 Apple 的通用 App Store 地址 |

阿语和日语首頁使用各自 App 的计算器和私人空间实拍，计算器指南沿用同语言的画面。每张图提供 360px 與 720px 的 JPEG，其他指南继续使用原素材。
