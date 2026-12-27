# W KY

網站：https://onghenrykingying.github.io/wky-blog/

## 寫新文章

1. 撳 **[寫新文章](https://github.com/onghenrykingying/wky-blog/new/main?filename=posts%2Fmy-new-post.md&value=---%0Atitle%3A%20%E6%96%87%E7%AB%A0%E6%A8%99%E9%A1%8C%0Adate%3A%202027-01-01%0Acover%3A%20%0Adescription%3A%20%E4%B8%80%E5%8F%A5%E7%B0%A1%E4%BB%8B%EF%BC%88Google%20%E5%90%8C%E5%88%86%E4%BA%AB%E9%80%A3%E7%B5%90%E6%99%82%E6%9C%83%E8%A6%8B%E5%88%B0%EF%BC%89%0A---%0A%0A%E5%96%BA%E5%91%A2%E5%BA%A6%E9%96%8B%E5%A7%8B%E5%AF%AB%E3%80%82%E9%9A%94%E4%B8%80%E8%A1%8C%E5%B0%B1%E4%BF%82%E6%96%B0%E4%B8%80%E6%AE%B5%E3%80%82%0A)**，會打開一個已經填好格式嘅頁面。
2. 改檔案名（英文，例如 `my-trip-to-tokyo.md`），呢個會變成網址。
3. 填標題同日期，寫內容，然後撳綠色嘅 **Commit changes**。
4. 等大約一分鐘，文章就會出現喺網站，並且自動按日期排好。

改舊文章：入去 [`posts`](posts) 揀嗰篇，撳鉛筆圖示，改完再撳 **Commit changes**。

### 加相

1. 將相拉入 [images 資料夾](https://github.com/onghenrykingying/wky-blog/upload/main/images)（用 JPG 或 PNG，最好細過 1 MB）。
2. 封面：喺文章頂寫 `cover: photo.jpg`。
3. 文章入面：寫 `![相片說明](photo.jpg)`。

### 格式

| 你寫 | 效果 |
|---|---|
| `## 小標題` | 小標題 |
| `**粗體**` | **粗體** |
| `*斜體*` | *斜體* |
| `[文字](https://…)` | 連結（直接貼網址都得） |
| `- 項目` | 列點 |
| `> 引用` | 引用 |

注意：呢度所有檔案都係公開嘅，草稿都唔例外。未想公開嘅嘢唔好放上嚟。

## Podcast

唔使做任何嘢。Podcast 頁會直接讀取 Buzzsprout，出咗新一集就會自動顯示。

## 用自己嘅 domain

買咗 domain 之後，去 **Settings → Pages → Custom domain** 填入去，再跟 [GitHub 嘅說明](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site)喺賣 domain 嗰間公司設定 DNS。

## 檔案

`about.md` 係 About 頁，`assets/style.css` 係設計，`build.py` 將所有嘢砌成網站（電腦上可以用 `python3 build.py` 試）。
