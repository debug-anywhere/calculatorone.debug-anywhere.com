# Privela 官网多语言与长尾搜索

官网与 App Store 1.6 的 10 种语言对齐，阿语另设埃及入口，共 11 个语言地区组合。每个入口包含首页与七篇指南（88 个页面，含 77 个指南页面）。英语首页及原有三篇指南保留正文，新英语指南和其他语言使用 JSON 生成。支持、隐私政策和使用条款保留英文原文。

使用 `python3 _tools/render_locales.py` 生成静态 HTML、语言切换菜单、相关文章、结构化数据和 sitemap。GitHub Pages 直接发布静态文件。

| 验收场景 | 验证方法 |
| --- | --- |
| 页面和翻译数据一致，URL 不漂移 | `python3 _tools/render_locales.py --check` |
| 语言、指南、双向 hreflang、同主题切换、站内链接、图片及下载活动 | `PYTHONDONTWRITEBYTECODE=1 python3 _tools/check_locales.py` |
| 5 种屏宽、首屏按钮、语言菜单及阿语 RTL | `python3 _tools/check_localized_layout.py` |
| 上线后页面、sitemap 及资源可访问 | `python3 _tools/check_locales.py --base https://calculatorone.debug-anywhere.com` |
| 地区可用性 | Apple Lookup API；简中保留供应地区提示，使用通用 App Store 地址 |

埃及与沙特共用标准阿语内容。水印指南复用 1.6 真实 UI 商店截图，各语言都有相应素材。照片详情使用真实英文或阿语照片预览；现有相册、计算器及实况截图继续使用。所有新图提供 360px 和 720px JPEG。

## 下载归因与 CPP

所有页面内下载按钮携带同一个 Apple provider token `123939731` 和媒体类型 `8`。主题归因跨语言共用，避免小样本拆分导致指标隐藏。地区首页活动继续独立。

| 指南路径 | Apple 活动 | CPP |
| --- | --- | --- |
| `calculator-photo-vault` | `privela-web-calculator` | Calculator Vault（英文、日语、阿语、繁中） |
| `import-live-photos` | `privela-web-live` | Live Photo Vault（英文） |
| `transfer-private-vault` | `privela-web-transfer` | Offline Photo Vault（英文） |
| `hide-photos-and-videos` | `privela-web-hide` | Offline Photo Vault（英文） |
| `add-watermark-to-photos` | `privela-web-watermark` | 默认产品页 |
| `remove-photo-location` | `privela-web-gps` | 默认产品页 |
| `offline-photo-vault` | `privela-web-offline` | Offline Photo Vault（英文） |

CPP 当前本地化范围已通过 App Store Connect API 回读。其他语言使用当地默认产品页，保留主题活动；新增 CPP 本地化需要单独审核通过后更新映射。首页地区活动为 `/ar-eg/` `privela-web-eg`，`/ar-sa/` `privela-web-sa`，`/ja/` `privela-web-jp`，`/zh-hant/` `privela-web-tw`；其他首页使用 `privela-web-home`。支持 Calculator Vault 本地化的首页使用该 CPP。Safari Smart App Banner 使用系统行为，归因以正文下载按钮为准。

上线后在 Google Search Console 的现有域名属性提交 `/sitemap.xml`，观察各指南的查询、曝光、点击、CTR 和索引状态；在 App Store Connect Analytics → Acquisition → Campaigns 按活动及 Territory 观察首次下载、收入和订阅，并核对 CPP 转化。观察 7、14、28 天，指标低于 Apple 五次下载等披露阈值时记录为不可见，不视作零。官网目前没有独立点击统计服务；后续若接入，应先确定站点统计提供方与隐私条款。不得用虚假下载测试归因。
