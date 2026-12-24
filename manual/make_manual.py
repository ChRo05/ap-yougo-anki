"""操作マニュアル（1枚のHTML）を作る。画面写真とQRコードを中に埋め込み、通信なしで読める。
使い方：python3 manual/shots.py && python3 manual/make_manual.py  → manual/index.html
語数などの数字は index.html の中のデータから数える。
"""
import base64
import io
import json
import re
from pathlib import Path

import qrcode
import qrcode.image.svg
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / 'manual' / 'img'
APP_URL = 'https://chro05.github.io/ap-yougo-anki/'
VERSION = '第7版（2026-12-24）'

db = json.loads(re.search(r'const DB=(\{.*?\});\n', (ROOT / 'index.html').read_text(encoding='utf-8'), re.S).group(1))
learn = [i for i in db['items'] if not i['h']]
N = {r: sum(1 for i in learn if i['r'] == r) for r in range(4)}
EX = [i for i in learn if i.get('l')]
EX_OK = sum(1 for i in EX if not i.get('u'))


def shot(name, alt, w=300):
    im = Image.open(IMG / f'{name}.png').convert('RGB')
    W, H = im.size
    im = im.resize((int(W * 0.7), int(H * 0.7)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=80, optimize=True)
    assert len(alt) <= 80, (name, len(alt))
    src = 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()
    return f'<figure class="shot" style="max-width:{w}px"><img src="{src}" alt="{alt}" loading="lazy"></figure>'


def qr_svg(url):
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2)
    svg = img.to_string(encoding='unicode')
    return svg.replace('<svg ', '<svg role="img" aria-label="アプリを開くQRコード（URLは右に書いてあります）" ', 1)


def link(text):
    return re.sub(r'(https?://[^ 　。）]+)', lambda m: f'<a class="url" href="{m.group(1)}">{m.group(1)}</a>', text)


def block(title, img, items, sub=''):
    lis = ''.join(f'<li><span class="n">{k + 1}</span><span>{t}</span></li>' for k, t in enumerate(items))
    return f'<div class="pair">{img}<div><h3>{title}</h3>{sub}<ol class="nums">{lis}</ol></div></div>'


BADGE = ('<div class="jbadge" role="img" aria-label="学習教材コンテンツ事務局"><svg class="jbadge-ic" viewBox="0 0 24 20" aria-hidden="true">'
         '<path d="M1 3c3-1.6 6.5-1.6 10 .6V19c-3.5-2.2-7-2.2-10-.6z M13 3.6c3.5-2.2 7-2.2 10-.6v15.4c-3-1.6-6.5-1.6-10 .6z" fill="currentColor"/></svg>'
         '<span class="jbadge-bar" aria-hidden="true"></span><span class="jbadge-text" aria-hidden="true">学習教材コンテンツ事務局</span></div>')

CSS = """
:root{--bg:#E9EFF2;--paper:#fff;--ink:#14283A;--sub:#4A5D6C;--line:#C3D0D8;--accent:#0B5CAD;--soft:#DCE7EE;--mark:#FFE873;--ng:#C62828;
--font:"UD デジタル 教科書体 NK-R","UD Digi Kyokasho NK-R","BIZ UDPGothic","Hiragino Sans","Meiryo",sans-serif}
@media (prefers-color-scheme:dark){:root{--bg:#0F1A23;--paper:#1A2935;--ink:#EAF1F5;--sub:#A9BBC8;--line:#35495A;--accent:#7DB9F5;--soft:#24384A;--mark:#5C5112;--ng:#FF9A90}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--font);font-size:17px;line-height:1.6;letter-spacing:.05em}
main{max-width:820px;margin:0 auto;padding:16px}
h1{font-size:26px;line-height:1.35;margin:14px 0 4px}h2{font-size:21px;margin:34px 0 10px;padding-top:10px;border-top:2px solid var(--line)}h3{font-size:18px;margin:0 0 6px}
p{margin:0 0 10px}a{color:var(--accent)}
.muted{color:var(--sub);font-size:15px}
.card{background:var(--paper);border:1.5px solid var(--line);border-radius:12px;padding:16px;margin:12px 0}
.hero{display:grid;grid-template-columns:150px 1fr;gap:16px;align-items:center}
.hero svg{width:150px;height:150px;background:#fff;border-radius:8px}
.url{font-size:15px;overflow-wrap:anywhere}
.steps{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:0;padding:0;list-style:none}
.steps li{background:var(--paper);border:1.5px solid var(--line);border-radius:12px;padding:12px}
.steps b{display:block;color:var(--accent)}
.pair{display:grid;grid-template-columns:300px 1fr;gap:18px;align-items:start;margin:16px 0}
.shot{margin:0;border:1.5px solid var(--line);border-radius:14px;overflow:hidden;background:var(--paper)}
.shot img{display:block;width:100%;height:auto}
.nums{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px}
.nums li{display:flex;gap:10px;align-items:flex-start}
.n{flex:none;width:26px;height:26px;border-radius:50%;background:var(--ng);color:#fff;font-weight:bold;font-size:15px;line-height:26px;text-align:center;letter-spacing:0}
table{border-collapse:collapse;width:100%;background:var(--paper);font-size:15px}
th,td{border:1.5px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
th{background:var(--soft)}
.toc{columns:2;font-size:15px}
.toc a{text-decoration:none}
.note{background:var(--soft);border-radius:10px;padding:10px 12px;font-size:15px}
.jbadge{display:inline-flex;align-items:center;gap:8px;border:1.5px solid var(--ink);background:var(--paper);color:var(--ink);border-radius:12px;padding:6px 10px}
.jbadge-ic{width:22px;height:18px}.jbadge-bar{width:1.5px;height:18px;background:var(--ink)}.jbadge-text{font-weight:bold;font-size:13px;white-space:nowrap}
@media (max-width:640px){.pair{grid-template-columns:1fr}.pair .shot{max-width:300px;margin:0 auto}.steps{grid-template-columns:1fr}.hero{grid-template-columns:1fr}.hero svg{margin:0 auto}.toc{columns:1}}
@media print{body{background:#fff}h2{break-before:auto}.pair{break-inside:avoid}}
"""


def main():
    s = []
    s.append(f'''<header>{BADGE}<h1>応用情報技術者用語暗記アプリ 操作マニュアル</h1>
<p class="muted">{VERSION}　対象：応用情報技術者試験（AP）を受ける高校生・大学生・社会人。この試験は2026年度で終了します（IPA発表）</p></header>
<div class="card hero">{qr_svg(APP_URL)}<div><p><b>スマホのカメラで読むと、アプリが開きます</b></p>
<p class="url"><a href="{APP_URL}">{APP_URL}</a></p>
<p class="muted">無料。登録もインストールもいりません。記録はあなたの端末の中だけに残り、どこにも送りません。</p></div></div>''')
    toc = [('start', 'はじめに：3つだけ'), ('home', 'ホーム'), ('quiz', '5問クイズ'), ('cards', 'カードで覚える'),
           ('genre', 'ジャンル'), ('weak', '弱点・学習ログ・設定'), ('star', '★（重要度）の決め方'),
           ('ai', '解説とAIの注釈'), ('keep', '記録を消さないために'), ('offline', '通信のない所で使う'),
           ('faq', '困ったとき'), ('src', '出典')]
    s.append('<nav class="card" aria-label="目次"><h3>目次</h3><ol class="toc">' + ''.join(f'<li><a href="#{a}">{t}</a></li>' for a, t in toc) + '</ol></nav>')

    s.append('''<h2 id="start">1. はじめに：3つだけ</h2><ol class="steps">
<li><b>① 開く</b>上のQRコードを読むか、URLを開く</li>
<li><b>② 解く</b>「5問クイズを始める」を押す。1〜2分で終わる</li>
<li><b>③ 残す</b>ブックマークか、ホーム画面に追加する。次も同じURLから開く</li></ol>
<p class="muted">赤い番号は、写真の中の場所と、右の説明の番号が対応しています。</p>''')

    s.append('<h2 id="home">2. ホーム</h2>' + block('ホーム', shot('01_home', 'ホーム画面。上に重要度の絞り込み、中央に5問クイズとカードのボタン、下に4つのタブ。'), [
        '重要度で絞り込む。★★★は過去問によく出た語。「すべて」で全部',
        f'5問クイズ。まずはここ。クイズは解説がある語（いまは{len(EX)}語）から出ます',
        f'カードで覚える。{len(learn):,}語すべてから、★の多い語の順に出ます',
        '下のタブで、ホーム・ジャンル・弱点・ログを切り替える']))

    s.append('<h2 id="quiz">3. 5問クイズ</h2>' + block('答える', shot('02_quiz', 'クイズ画面。上に説明文、下に4つの語の選択肢。'), [
        '説明を読む', '合う語を1つ押す（パソコンは数字キー1〜4でも選べます）'])
        + block('答えを確かめる', shot('03_quiz_answer', 'クイズの答えの画面。正解に○、下に解説と図、AIの注釈、自信なしと次へのボタン。'), [
            '○が正解。間違えた語には×が付きます。点数は下がりません',
            'AIの注釈と出典。「出典」を押すと、根拠の資料と問番号が出ます',
            '正解でも自信がないときは「自信なし」。弱点に入ります',
            '「次へ」で次の問題。5問で1セット']))

    s.append('<h2 id="cards">4. カードで覚える</h2>' + block('表', shot('04_card_front', 'カードの表。左上に重要度の星、中央に語。'), [
        '重要度（★の数）', '語を見て意味を思い出す。カードを押すとめくれます（スペースキーでも）'])
        + block('裏（解説がある語）', shot('05_card_back', 'カードの裏。一言で言うと、図、身近な例え、試験対策の要点、覚え具合の4つのボタン。'), [
            '「AI点検済み」は、AIが書き、過去問題と公的資料などに照らしてAIが点検した解説に付く印です。製作者が確認した語には付きません',
            '一言で言うと。続いて身近な例え、試験対策の要点（問番号つき）',
            '図。語の流れや関係を見て覚えます',
            '覚え具合を4段階で押す。ボタンの下が次に出る日。右へ払うと「簡単」、左へ払うと「覚えていない」（キーは1〜4）'])
        + block('裏（解説がまだない語）', shot('06_card_back_pos', 'カードの裏。シラバスでの位置の図、同じ分類の語、解説がない語のお知らせ。'), [
            'シラバスでの位置（大分類 › 中分類 › 小分類）と、同じ分類の語',
            '解説がまだない語の印。位置と、まとめる語・含まれる語で覚えます',
            'シラバスのページと、直近10回の科目A（旧・午前）で出た回数']))

    s.append('<h2 id="genre">5. ジャンル</h2>' + block('分野を選ぶ', shot('07_genre', 'ジャンル画面。重要度の絞り込みと、テクノロジ系・マネジメント系・ストラテジ系の9つの大分類。'), [
        '重要度で絞り込む（ホームと同じ設定）',
        '大分類 → 中分類 → 小分類の順に選ぶ。右の数字は「覚えた語 / 語の数」'])
        + block('小分類', shot('08_leaf', '小分類の画面。5問クイズとカードのボタン、語の一覧と重要度。'), [
            'その小分類だけで5問、またはカード',
            '語の一覧。太字の見出しは、関連する語をまとめるためのもの（クイズには出ません）']))

    s.append('<h2 id="weak">6. 弱点・学習ログ・設定</h2>' + block('弱点', shot('09_weak', '弱点画面。克服した数、弱点を5問つぶすボタン、カードで5枚のボタン。'), [
        '克服した数。間違えた語、「難しい」「覚えていない」「自信なし」の語がたまります',
        '弱点を5問つぶす（解説がある語）', '弱点をカードで5枚。2回続けて正解（カードは「普通」か「簡単」）で外れます'])
        + block('学習ログ', shot('10_log', '学習ログ画面。連続学習日数などの数字、重要度別の習得数、7日の学習数のグラフ。'), [
            '連続学習日数・正答率・学習時間・弱点の克服',
            '★ランク別の習得数（例：★★★ 54語中 12語）',
            'この7日の学習数と、大分類別の習得度。「覚えた」は、次に出る日が2日以上先で弱点でない語'])
        + block('設定', shot('11_settings', '設定画面。ルビ、画面の色、正誤の音と振動、記録のコピーと復元のボタン。'), [
            'ルビ（ふりがな）と画面の色。ルビは画面右上のボタンでも切り替わります（全部→タップ→なし）',
            '記録をコピー', '貼り付けて復元']))

    s.append(f'''<h2 id="star">7. ★（重要度）の決め方</h2>
<p>IPAが公開している応用情報技術者試験の午前問題（いまの科目A。令和3年度春期〜令和7年度秋期の10回）で、その語が出た回の数を数えました。</p>
<table><thead><tr><th scope="col">重要度</th><th scope="col">出た回の数</th><th scope="col">語の数</th></tr></thead><tbody>
<tr><td>★★★ 重要度3</td><td>7〜10回</td><td>{N[3]}語</td></tr><tr><td>★★ 重要度2</td><td>3〜6回</td><td>{N[2]}語</td></tr>
<tr><td>★ 重要度1</td><td>1〜2回</td><td>{N[1]}語</td></tr><tr><td>★なし</td><td>0回（シラバスにだけある語）</td><td>{N[0]:,}語</td></tr></tbody></table>
<p class="muted">字が同じでも、シラバスと違う意味で出た問題は数えていません。2026年度からの試験はCBT方式で問題が公開されないため、この10回で数えています。</p>''')

    s.append(f'''<h2 id="ai">8. 解説とAIの注釈</h2>
<p>解説は、IPAのシラバスと公開過去問、公的機関や規格の公式ページを根拠に、AIが下書きしました。いまは{len(EX)}語（★★★と★★の全部と、ほか{sum(1 for i in EX if i["r"]<2)}語）にあり、製作者が確認を終えた語は{EX_OK}語です。ほかの語は、AIが過去問題と公的資料などに照らして点検し、「AI点検済み」の印を付けています。</p>
<p class="note">{db['aiNote']}</p>
<p class="muted">この注釈は、すべての解説の下に出ます。製作者が確認した語でも外しません。語ごとの出典（資料名・問番号）は、解説の下の「出典」を押すと出ます。</p>''')

    s.append('''<h2 id="keep">9. 記録を消さないために</h2>
<p>記録は、開いた端末の、そのブラウザの中だけにあります。別のブラウザや別の端末には引き継がれません。</p>
<p>端末を変えるとき：設定の「記録をコピー」→ 文字をメモなどに保管 → 新しい端末で設定を開き、文字を貼って「貼り付けて復元」。</p>
<p class="muted">ブラウザの履歴やサイトのデータを消すと、記録も消えます。</p>''')

    s.append('''<h2 id="offline">10. 通信のない所で使う</h2>
<p>一度URLから開くと、次からは通信がなくても開けます（電車の中など）。同じURLから開いてください。</p>
<p class="muted">パソコンでファイルとして持ち歩くこともできます：ページを右クリック →「名前を付けて保存」→ 保存したファイルをダブルクリック。ただし記録はURLで開いたときとは別になります。</p>''')

    s.append('''<h2 id="faq">11. 困ったとき</h2><table><thead><tr><th scope="col">こんなとき</th><th scope="col">やること</th></tr></thead><tbody>
<tr><td>開けない</td><td>別のブラウザ（Chrome、Safari、Edge）で開く</td></tr>
<tr><td>記録が消えた</td><td>同じ端末の同じブラウザで開いているか確かめる。バックアップの文字があれば、設定から復元する</td></tr>
<tr><td>クイズのボタンが押せない</td><td>重要度の絞り込みを「すべて」「★★★」「★★」のどれかにする。クイズは解説がある語から出ます</td></tr>
<tr><td>ふりがなを消したい・出したい</td><td>画面右上の「ルビ」ボタンを押す（全部→タップ→なし）</td></tr>
<tr><td>ふりがなの読みがおかしい</td><td>ふりがなは自動で付けています。誤った読みを見つけたら、<a href="https://docs.google.com/forms/d/e/1FAIpQLScLtb47YfkpsdGQOEHch7tLY0AkCXRGgyC7BYW2plznHrOh0w/viewform" target="_blank" rel="noopener">誤りの報告・感想フォーム</a>から教えてください</td></tr>
<tr><td>解説・図・★の誤りを見つけた。感想を伝えたい</td><td><a href="https://docs.google.com/forms/d/e/1FAIpQLScLtb47YfkpsdGQOEHch7tLY0AkCXRGgyC7BYW2plznHrOh0w/viewform" target="_blank" rel="noopener">誤りの報告・感想フォーム</a>から、語の名前を添えて送ってください。1〜2分で終わります。名前は書きません。返信がほしいときだけ、メールアドレスを書いてください。設定の画面の「フォームを開く」からも送れます</td></tr>
<tr><td>端末を変える</td><td>設定の「記録をコピー」と「貼り付けて復元」を使う</td></tr></tbody></table>''')

    s.append('<h2 id="src">12. 出典</h2>' + ''.join(f'<p class="muted">{link(c)}</p>' for c in db['cite']))
    s.append(f'<p class="muted">配布元：学習教材コンテンツ事務局　制作：個人開発　{VERSION}</p>')

    html = f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>応用情報技術者用語暗記アプリ 操作マニュアル</title><style>{CSS}</style></head><body><main>{''.join(s)}</main></body></html>'''
    out = ROOT / 'manual' / 'index.html'
    out.write_text(html, encoding='utf-8')
    print('manual', round(len(html.encode()) / 1024), 'KB')


main()
