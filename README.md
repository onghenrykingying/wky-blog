# W KY

網站：https://np0816wwry.com

## 寫新文章

1. 撳 **[寫新文章](https://github.com/onghenrykingying/wky-blog/new/main?filename=posts%2Fmy-new-post.md&value=---%0Atitle%3A%20%E6%96%87%E7%AB%A0%E6%A8%99%E9%A1%8C%EF%BC%88%E5%8D%B3%E4%BF%82%E9%A0%81%E9%9D%A2%E4%B8%8A%E5%98%85%20H1%EF%BC%89%0Aseo_title%3A%20%0Adate%3A%202027-01-01%0Adescription%3A%20%E4%B8%80%E5%85%A9%E5%8F%A5%E7%B0%A1%E4%BB%8B%EF%BC%8CGoogle%20%E5%90%8C%E5%88%86%E4%BA%AB%E9%80%A3%E7%B5%90%E6%99%82%E6%9C%83%E8%A6%8B%E5%88%B0%EF%BC%88%E5%A4%A7%E7%B4%84%2060%20%E8%87%B3%2080%20%E5%80%8B%E4%B8%AD%E6%96%87%E5%AD%97%EF%BC%89%0Atags%3A%20%E6%A8%99%E7%B1%A4%E4%B8%80%2C%20%E6%A8%99%E7%B1%A4%E4%BA%8C%0Acover%3A%20%0Acover_alt%3A%20%0A---%0A%0A%E5%96%BA%E5%91%A2%E5%BA%A6%E9%96%8B%E5%A7%8B%E5%AF%AB%E3%80%82%E9%A0%AD%E5%85%A9%E4%B8%89%E5%8F%A5%E5%85%88%E8%AC%9B%E9%87%8D%E9%BB%9E%E3%80%82%0A%0A%23%23%20%E5%B0%8F%E6%A8%99%E9%A1%8C%0A%0A%E9%9A%94%E4%B8%80%E8%A1%8C%E5%B0%B1%E4%BF%82%E6%96%B0%E4%B8%80%E6%AE%B5%E3%80%82%0A)**，會打開一個已經填好格式嘅頁面。
2. 改檔案名（英文，例如 `my-trip-to-tokyo.md`），呢個會變成網址。
3. 填標題同日期，寫內容，然後撳綠色嘅 **Commit changes**。
4. 等大約一分鐘，文章就會出現喺網站，並且自動按日期排好。

改舊文章：入去 [`posts`](posts) 揀嗰篇，撳鉛筆圖示，改完再撳 **Commit changes**。

### 加相

1. 將相拉入 [images 資料夾](https://github.com/onghenrykingying/wky-blog/upload/main/images)（用 JPG 或 PNG，最好細過 1 MB）。
2. 封面：喺文章頂寫 `cover: photo.jpg`。
3. 文章入面：寫 `![相片說明](photo.jpg)`。

### 文章頂嗰幾行

| 欄位 | 係咩 |
|---|---|
| `title` | 文章標題，即係頁面嘅 H1。必填 |
| `seo_title` | Google 同瀏覽器分頁顯示嘅標題。唔填就用「標題 \| W KY」 |
| `date` | 發佈日期。必填 |
| `updated` | 之後大改過內容先加，寫改嘅日期 |
| `description` | Google 搜尋結果嘅簡介 |
| `tags` | 標籤，用逗號分開 |
| `cover`、`cover_alt` | 封面圖檔名，同一句形容張圖嘅文字 |

Schema、sitemap、RSS 同分享預覽都會由呢啲欄位自動產生。

### 格式

| 你寫 | 效果 |
|---|---|
| `## 小標題` | 小標題 |
| `**粗體**` | **粗體** |
| `*斜體*` | *斜體* |
| `[文字](https://…)` | 連結（直接貼網址都得） |
| `- 項目` | 列點 |
| `> 引用` | 引用 |
| `### 細標題` | 小標題下面再分 |
| `![說明](photo.jpg "圖片下面嘅字")` | 圖片，下面有字 |
| `\| 欄 \| 欄 \|` | 表格 |

注意：呢度所有檔案都係公開嘅，草稿都唔例外。未想公開嘅嘢唔好放上嚟。

## Podcast

唔使做任何嘢。Podcast 頁會直接讀取 Buzzsprout，出咗新一集就會自動顯示。

## Domain

`np0816wwry.com` 喺 Namecheap 買，DNS 指去 GitHub Pages（四條 A record 同一條 `www` CNAME）。記住每年續期。設定喺 **Settings → Pages → Custom domain**。

## 檔案

`about.md` 係 About 頁，`assets/style.css` 係設計，`build.py` 將所有嘢砌成網站。

- `python3 build.py`：喺電腦砌一次，出嚟嘅網站喺 `_site`
- `python3 tools/check.py posts/文章.md`：檢查標題、簡介、圖片同連結
- `python3 tools/image.py 相片 english-name`：縮細張相，刪除 GPS 位置，放入 `images`
- `python3 tools/publish.py posts/文章.md`：檢查、上載，再確認已經出咗街
