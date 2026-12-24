# ap-yougo-anki（応用情報技術者用語暗記アプリ）

応用情報技術者試験（AP）のシラバス Ver.1.7.2（旧表記 Ver.7.2）の用語を、5問クイズとカードで覚えるアプリ。
配るのはリポジトリ直下の `index.html` の1枚だけ（GitHub Pages：https://chro05.github.io/ap-yougo-anki/ ）。
通信なし・Webフォントなしで動き、記録は端末のブラウザの中だけに残る。`sw.js` で、一度開けば通信のない所でも開ける。

操作マニュアル：https://chro05.github.io/ap-yougo-anki/manual/

配布元：学習教材コンテンツ事務局　制作：個人開発。無料。

## 作り方

```
pip install fugashi unidic-lite qrcode pillow playwright
python3 build/build.py                               # data/ の3つのCSV → index.html
python3 manual/shots.py && python3 manual/make_manual.py   # 画面写真 → manual/index.html
python3 test/shot.py index.html test/shots           # 全画面を操作して撮り、エラーを確かめる
python3 test/quiz_check.py                           # クイズの選択肢の決まりを確かめる
```

作るときは、Drive の 03_教材コンテンツ にある `05_解説下書き.csv`・`08_★2_解説下書き.csv`・`06_用語カード.csv` を `data/` に置く。
元データは制作用で配布しないため、リポジトリには入れない（.gitignore）。直すときは Drive 側を直し、写し直してから作り直す。

## 中身

| 場所 | 中身 |
|---|---|
| build/build.py | CSV → JSON → 1枚のHTML。ふりがなの自動付与（fugashi＋unidic-lite）、図の組み立て |
| src/app.js | 画面と動き（05_情報科用語暗記アプリと同じ間隔反復・5問クイズ・弱点・学習ログ） |
| src/style_base.css | 見た目（05_情報科用語暗記アプリと同じ） |
| src/style_ap.css | AP版で足した部品（★の表示、絞り込み、関連する語、AIの注釈、事務局バッジ） |
| sw.js | 通信のない所でも開ける仕組み |
| manual/ | 操作マニュアル（make_manual.py で1枚のHTMLにする。画面写真は manual/img に撮る） |
| test/shot.py | 全画面を操作して撮る |
| test/quiz_check.py | クイズの選択肢が決まりどおりかを1万回確かめる |
| test/cards50.py | 解説がある語のカード裏を全部撮る |
| docs/03_機能仕様.md | 実装の記録（収録数・間隔反復・クイズ・図・まだないもの） |

## データの決まり

- 学習カード 4,946語＋グループ見出し 53件（`06_用語カード.csv` の「役割」列）。グループ見出しはクイズ・カード・★の数に入れない
- ★ランク：IPA公開の午前問題（令和3年度春期〜令和7年度秋期の10回）で出た回の数。★★★ 7〜10回／★★ 3〜6回／★ 1〜2回／なし 0回
- 解説：`05_解説下書き.csv`（50語）と `08_★2_解説下書き.csv`（210語）。合わせて ★★★ 54／★★ 190／★ 4／★なし 12。「承認」列に○がある語だけ「AI点検済み」の印を外す（v1.6 は承認済み50語・残り210語）。AIの注釈は全部の解説に出す（確認済みでも外さない）
- クイズは解説がある語から出す。誤答の選択肢は、同じ小分類 → 同じ大分類 → 全体の順で選び、親・子・関連カードの語は除く
- 出典：IPA「応用情報技術者試験（レベル3）シラバス Ver.1.7.2」 https://www.ipa.go.jp/shiken/syllabus/gaiyou.html 。シラバスのPDFと過去問の問題文はアプリに含めない
