# Privela 官网多语言

官网覆盖 App Store 1.5 的 10 种语言，阿语分别提供埃及和沙特入口，共 11 个语言地区组合。英语首页与指南保留原本的 HTML 正文，其他语言的首页和三篇指南从本目录的 JSON 生成。支持、隐私政策和使用条款保留英文原文，入口标明语言。

修改翻译后运行 `python3 _tools/render_locales.py`。提交 JSON、输出的静态 HTML 和 sitemap。GitHub Pages 直接发布 HTML，不需要运行 Python。

| 验收场景 | 验证方法 |
| --- | --- |
| 页面和翻译数据一致，URL 不漂移 | `python3 _tools/render_locales.py --check` |
| 11 个语言地区组合和 4 类页面、双向 hreflang、同主题切换、站内链接与图片 | `PYTHONDONTWRITEBYTECODE=1 python3 _tools/check_locales.py` |
| 5 种屏宽的页面边界、首屏按钮、语言菜单开合及 Arabic RTL | `python3 _tools/check_localized_layout.py`，可用 `PRIVELA_CHROME` 覆盖 Chrome 路径 |
| 上线后页面、sitemap 和资源返回 HTTP 200 | 为 `check_locales.py` 增加 `--base https://calculatorone.debug-anywhere.com` |
| 门店地区可用性 | 用 Apple Lookup API 核对对应地区。简中页面保留地区提示，并链接 Apple 的通用 App Store 地址 |

埃及和沙特共用阿语的 App 实拍。阿语和日语首页使用对应语言的计算器与私人空间截图，计算器指南沿用同语截图。每张图提供 360px 和 720px 两种尺寸。

## 官网下载归因

| 官网入口 | 目标 App Store 店面 | App Store Connect 活动 |
| --- | --- | --- |
| `/ar-eg/` | 埃及 | `privela-web-eg` |
| `/ar-sa/` | 沙特 | `privela-web-sa` |
| `/ja/` | 日本 | `privela-web-jp` |
| `/zh-hant/` | 台湾 | `privela-web-tw` |

两套阿语入口复用 `ar-SA.json`，各自拥有 URL、店面和活动参数。四个入口的首页与计算机指南下载按钮都指向同一个 Calculator Vault 自定义产品页。Apple 根据用户的店面和语言呈现对应素材。实况照片与迁移指南继续链接到相应店面的默认商品页，其下载按钮也携带各自的活动参数。Safari 系统 Smart App Banner 沿用系统行为，活动统计以页面内下载按钮为准。

上线前确认 Calculator Vault 包含日语、阿语和繁中且已获批。上线后用各店面的 iPhone 验证点击是否打开正确素材，再到 App Store Connect 的 Analytics → Acquisition → Campaigns 按活动名称查看数据。活动需要达到 Apple 的报表阈值才会显示。
