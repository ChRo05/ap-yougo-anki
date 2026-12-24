"""応用情報技術者用語暗記アプリ（AP版）を1ファイルのHTMLに組み立てる。
解説は data/05_解説下書き.csv（★★★）に、data/08_★2_解説下書き.csv（★★）があれば足して使う。

使い方：python3 build/build.py                 （data/ の2つのCSV → index.html）
　　　　python3 build/build.py 05.csv 06.csv 出力先.html
- 元データ（CSV）は読むだけで変えない
- ふりがなは自動付与（fugashi + unidic-lite）。誤読の可能性がある
- 「承認」列に○がある解説だけ「AI点検済み」の表示を外す（空欄やほかの文字は外さない）
"""
import csv, json, re, sys, unicodedata
from collections import OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
VER = '1.6（2026-12-24）'
# IPAが2026-12-22に版番号の付け方だけを変えた（中身は同じ）。CSVの原文は直さず、ここで新しい表記にそろえる
SYL_VER = ('シラバス Ver.7.2', 'シラバス Ver.1.7.2')
SEP = '／'

# ---------- ふりがな ----------
import fugashi
TAGGER = fugashi.Tagger()
KANJI = re.compile(r'[㐀-鿿々〆ヶ]')
# 自動付与で誤りやすい読みの手直し（語：読み）
FIX = {
    '主記憶': 'しゅきおく', '主キー': 'しゅキー', '外部キー': 'がいぶキー', '仮想記憶': 'かそうきおく',
    '待ち行列': 'まちぎょうれつ', '後入れ先出し': 'あといれさきだし', '先入れ先出し': 'さきいれさきだし',
    '基数': 'きすう', '補数': 'ほすう', '符号': 'ふごう', '上流工程': 'じょうりゅうこうてい', '下流工程': 'かりゅうこうてい',
    '要件定義': 'ようけんていぎ', '請負': 'うけおい', '内部統制': 'ないぶとうせい', '最頻値': 'さいひんち',
    '中央値': 'ちゅうおうち', '工数': 'こうすう', '稼働率': 'かどうりつ', '数値型': 'すうちがた',
    '分木': 'ぶんぎ', '分探索': 'ぶんたんさく', '2相': '2そう', 'プログラム間': 'プログラムかん', '他人': 'たにん', '即値': 'そくち',
    # v1.1（★★の解説で見つけた誤読）
    'どの局へ': 'どのきょくへ', '日本語': 'にほんご', '札をくれる': 'ふだをくれる', '札を見せれば': 'ふだをみせれば', '根本原因': 'こんぽんげんいん', '根本の': 'こんぽんの', '根本から': 'こんぽんから', '正しく': 'ただしく', '正しい': 'ただしい', '水道管': 'すいどうかん', '空になる': 'からになる', '鏡が映る': 'かがみがうつる', '一皿': 'ひとさら', '二人一組': 'ふたりひとくみ', '版を用意': 'はんをようい', '間の値': 'あいだのあたい', '（値）': '（あたい）', '分法': 'ぶんほう', '分探索木': 'ぶんたんさくぎ', '出入口': 'でいりぐち', '印刷所': 'いんさつじょ', '検問所': 'けんもんじょ', '預かり所': 'あずかりじょ', '何を': 'なにを', '何か': 'なにか', '何が': 'なにが', '何も': 'なにも', '1分間': '1ぷんかん', '前の版': 'まえのはん', '歯の定期': 'はのていき',
    # v1.3（★★の要点で見つけた誤読）
    '四つ': 'よっつ',
}
FIX_RE = re.compile('|'.join(sorted(map(re.escape, FIX), key=len, reverse=True)))


def kata2hira(s):
    return ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)


def align(surface, reading):
    """漢字の部分だけにふりがなを付ける。送り仮名は外に出す"""
    parts = re.findall(r'[㐀-鿿々〆ヶ]+|[^㐀-鿿々〆ヶ]+', surface)
    pat = ''.join('(.+?)' if KANJI.match(p) else re.escape(kata2hira(p)) for p in parts)
    m = re.fullmatch(pat, reading)
    if not m:
        return '{%s|%s}' % (surface, reading) if KANJI.search(surface) else surface
    out, gi = [], 0
    for p in parts:
        if KANJI.match(p):
            gi += 1
            out.append('{%s|%s}' % (p, m.group(gi)))
        else:
            out.append(p)
    return ''.join(out)


def ruby_plain(text):
    out = []
    for w in TAGGER(text):
        s = w.surface
        if not KANJI.search(s):
            out.append(s)
            continue
        kana = getattr(w.feature, 'kana', None)
        if not kana or kana == '*':
            out.append(s)
            continue
        out.append(align(s, kata2hira(kana)))
    # 形態素の区切りでは空白が消えるため、元の空白を戻す
    res, src = ''.join(out), text
    return restore_spaces(src, res)


def restore_spaces(src, res):
    if ' ' not in src and '　' not in src:
        return res
    # 元の文字列を基準に、ルビ記法を当てはめ直す
    plain = re.sub(r'\{([^|{}]+)\|[^{}]+\}', r'\1', res)
    if plain == src:
        return res
    tokens = re.findall(r'\{[^|{}]+\|[^{}]+\}|.', res)
    out, i = [], 0
    for t in tokens:
        base = t[1:t.index('|')] if t.startswith('{') else t
        while i < len(src) and src[i] in ' 　' and not base.startswith(src[i]):
            out.append(src[i]); i += 1
        out.append(t); i += len(base)
    out.append(src[i:])
    return ''.join(out)


def ruby(text):
    if not text:
        return ''
    out, last = [], 0
    for m in FIX_RE.finditer(text):
        out.append(ruby_plain(text[last:m.start()]))
        out.append(align(m.group(0), FIX[m.group(0)]))
        last = m.end()
    out.append(ruby_plain(text[last:]))
    return ''.join(out)


# ---------- 図解 ----------
def parse_fig(desc, term):
    """図の内容（文）から流れの図を作る（fig_override.json にない語の予備）。作れないものは None"""
    d = (desc or '').strip()
    if '→' not in d:
        return None
    nodes = [n.strip() for n in d.split('→') if n.strip()]
    nodes[-1] = re.sub(r'\s*の[^の→]*(図|流れ)$', '', nodes[-1]).strip()
    hl = next((i for i, n in enumerate(nodes) if n == term), -1)
    return {'t': 'F', 'n': nodes, 'h': hl}


# ---------- 読み込み ----------
def read_csv(path):
    raw = Path(path).read_bytes()
    for enc in ('utf-8-sig', 'cp932'):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    rows = list(csv.DictReader(text.splitlines(True)))
    return rows


def split(v):
    return [x.strip() for x in (v or '').split(SEP) if x.strip()]


def star(v):
    v = (v or '').strip()
    m = re.search(r'\d', v)
    if m:
        return int(m.group(0))
    return v.count('★') + v.count('⭐')


def build(p05, p06, out, fig_override=None):
    cards = read_csv(p06)
    expl = {r['カードID'].strip(): r for r in read_csv(p05)}
    p08 = Path(p05).parent / '08_★2_解説下書き.csv'
    if p08.exists():
        expl.update({r['カードID'].strip(): r for r in read_csv(p08)})
    warn = []

    # 分類：大・中・小の列は重複を除いた一覧なので、小分類→中分類→大分類の対応表で組み直す。
    # 対応表は分類が1つだけのカードから作る（小分類96・中分類23は名前が重ならない）
    s2m, m2b, spage = {}, {}, {}
    for r in cards:
        bs, ms, ss = split(r['大分類']), split(r['中分類']), split(r['小分類'])
        if len(bs) == len(ms) == len(ss) == 1:
            s2m.setdefault(ss[0], ms[0]); m2b.setdefault(ms[0], bs[0])
        ps = split(r['シラバス頁'])
        if len(ps) == len(ss) == 1:
            for sname, pg in zip(ss, ps):
                if pg.isdigit():
                    spage[sname] = min(spage.get(sname, 9999), int(pg))
    for r in cards:
        bs, ms, ss = split(r['大分類']), split(r['中分類']), split(r['小分類'])
        dm = {s2m.get(x) for x in ss}
        if None in dm or dm != set(ms) or {m2b.get(x) for x in dm} != set(bs):
            warn.append(f"分類の対応が取れない：{r['カードID']} {r['表示名']}")
    mpage, bpage = {}, {}
    for sname, m in s2m.items():
        mpage[m] = min(mpage.get(m, 9999), spage.get(sname, 9999))
    for m, bn in m2b.items():
        bpage[bn] = min(bpage.get(bn, 9999), mpage.get(m, 9999))
    # 大分類はシラバスの番号順（1〜9）
    SYL = ['基礎理論', 'コンピュータシステム', '技術要素', '開発技術', 'プロジェクトマネジメント',
           'サービスマネジメント', 'システム戦略', '経営戦略', '企業と法務']
    border = sorted(bpage, key=lambda x: (SYL.index(x) if x in SYL else 99, bpage[x]))
    big = OrderedDict((bn, i) for i, bn in enumerate(border))
    mkeys = sorted(m2b, key=lambda m: (big[m2b[m]], mpage.get(m, 9999)))
    mid = OrderedDict(((big[m2b[m]], m), i) for i, m in enumerate(mkeys))
    midx = {m: i for i, m in enumerate(mkeys)}
    skeys = sorted(s2m, key=lambda x: (midx[s2m[x]], spage.get(x, 9999)))
    sub = OrderedDict(((midx[s2m[x]], x), i) for i, x in enumerate(skeys))
    sidx = {x: i for i, x in enumerate(skeys)}

    items = []
    for r in cards:
        subs = []
        for x in split(r['小分類']):
            if x in sidx and sidx[x] not in subs:
                subs.append(sidx[x])
        items.append({
            'k': r['カードID'].strip(), 'p': r['表示名'].strip(), 'orig': r['元の見出し'].strip(),
            'h': 1 if r['役割'].strip() == 'グループ見出し' else 0, 's': subs,
            'pg': r['シラバス頁'].strip(), 'c': int(r['出題回数'] or 0), 'r': star(r['★ランク']),
            '_pa': split(r['親カード']), '_ch': split(r['子カード']),
        })

    # 名前→カードID（同名は分類が重なるものを優先）
    names = defaultdict(list)
    for it in items:
        names[it['p']].append(it)
        if it['orig'] != it['p']:
            names[it['orig']].append(it)

    def resolve(nm, it):
        m = re.match(r'(AP-\d+)', nm)
        if m:
            return m.group(1)
        c = names.get(nm, [])
        if not c:
            warn.append(f"関連の語が見つからない：{it['k']} {it['p']} → {nm}")
            return None
        if len(c) > 1:
            same = [x for x in c if set(x['s']) & set(it['s'])]
            c = same or c
        return c[0]['k']

    for it in items:
        it['pa'] = [k for k in (resolve(n, it) for n in it.pop('_pa')) if k and k != it['k']]
        it['ch'] = [k for k in (resolve(n, it) for n in it.pop('_ch')) if k and k != it['k']]

    ai_note = ''
    n_ex = 0
    RUBY_MIX = {'脆ぜい弱': '脆弱'}  # シラバスPDFのふりがな混入（03_教材コンテンツの方針：ふりがなは消してルビ機能で出す）
    for it in items:
        e = expl.get(it['k'])
        if not e:
            continue
        rel = split(e.get('関連カード', ''))
        if rel:
            it['rl'] = [k for k in (resolve(n, it) for n in rel) if k and k != it['k']]
        yomi = e.get('読み', '').strip()
        if yomi and KANJI.search(it['p']):
            it['yomi'] = kata2hira(yomi)
        if not e.get('一言で言うと', '').strip():
            continue
        n_ex += 1
        one, ex, pt = e['一言で言うと'].strip(), e['身近な例え'].strip(), e['試験対策の要点'].strip()
        it['l'] = [ruby(one), ruby(ex), ruby(pt)]
        q = one.replace(it['p'], '＿＿') if it['p'] and it['p'] in one else None
        if q:
            it['q'] = ruby(q)
        it['u'] = 0 if e.get('承認', '').strip() in ('○', '◯', '〇') else 1
        it['src'] = [x.strip() for x in re.split(r'\s*／\s*(?=出典：|照合に使った資料：)', e.get('出典', '').replace(*SYL_VER)) if x.strip()]
        why = e.get('根拠の原文', '').strip().replace(*SYL_VER)
        for a, z in RUBY_MIX.items():
            why = why.replace(a, z)
        it['why'] = why
        v = (fig_override or {}).get(it['k']) or parse_fig(e.get('図の内容', ''), it['p'])
        if v:
            it['v'] = v
        else:
            warn.append(f"図を作れなかった（位置の図で代用）：{it['k']} {it['p']}：{e.get('図の内容', '')}")
        note = e.get('AIの注釈', '').strip()
        if note and not ai_note:
            ai_note = re.split(r'出典：', note)[0].strip()
        if e.get('ライセンス', '').strip() and 'なし' not in e['ライセンス']:
            warn.append(f"CC BY-SA の解説あり（表示が必要）：{it['k']} {it['p']}")
    missing = set(expl) - {it['k'] for it in items}
    for k in sorted(missing):
        warn.append(f"05にあって06にないカードID：{k}")

    for it in items:
        y = it.pop('yomi', None)
        n = align(it['p'], y) if y else ruby(it['p'])
        # 英数字・カタカナと漢字が混ざる語は、漢字の部分だけにふりがなを付ける
        it['n'] = ruby(it['p']) if n.startswith('{%s|' % it['p']) and re.search(r'[0-9A-Za-zァ-ヶ]', it['p']) else n
        del it['orig']
        for key in ('pa', 'ch'):
            if not it[key]:
                del it[key]

    big_names = list(big)
    if len(big_names) == 9:
        area = [['テクノロジ系', [0, 1, 2, 3]], ['マネジメント系', [4, 5]], ['ストラテジ系', [6, 7, 8]]]
    else:
        warn.append(f'大分類が9つではない（{len(big_names)}）。分野の見出しを付けずに並べる')
        area = [['大分類', list(range(len(big_names)))]]
    short = {'コンピュータシステム': 'コンピュータ', 'プロジェクトマネジメント': 'プロジェクト',
             'サービスマネジメント': 'サービス'}

    db = {
        'ver': VER,
        'big': big_names, 'bigShort': [short.get(b, b) for b in big_names], 'area': area,
        'mid': [[bi, m] for (bi, m) in mid], 'sub': [[mi, s] for (mi, s) in sub],
        'items': items,
        'aiNote': ai_note or 'この解説はIPA公開資料などを基にAIが要約したものであり、正確でない場合があります。',
        'cite': [
            '対象の試験　いまの応用情報技術者試験（シラバス Ver.1.7.2。旧表記 Ver.7.2）です。IPAは、この試験を2026年度で終了すると発表しています（2026年12月22日公開） https://www.ipa.go.jp/shiken/syllabus/henkou/2026/20261222.html 。',
            '用語・分類・シラバスのページ　出典：情報処理推進機構（IPA）「応用情報技術者試験（レベル3）シラバス Ver.1.7.2」 https://www.ipa.go.jp/shiken/syllabus/gaiyou.html 。用語はシラバスの原文のまま使い、ふりがな・★ランク・解説・図・語のまとめ方を加えています（シラバスを基に作成）。シラバスのPDFはアプリに含めていません。',
            '★ランク　IPAが公開している応用情報技術者試験の午前問題（いまの科目A。令和3年度春期〜令和7年度秋期の10回）で、その語が出た回の数を数えて決めました。令和8年度からは問題が公開されていないため、この10回が最新です（ https://www.ipa.go.jp/news/2026/shiken_20261105.html ）。★★★＝7〜10回、★★＝3〜6回、★＝1〜2回、★なし＝0回。問題文はアプリに含めていません。',
            'ふりがなは自動で付けています。誤った読みが出ることがあります。',
            'このアプリはIPAが作成・承認・推薦したものではありません。内容は無保証です。',
        ],
        'maker': '配布元：学習教材コンテンツ事務局　制作：個人開発。無料の非公式学習アプリです。アプリのURL：https://chro05.github.io/ap-yougo-anki/ 使い方は操作マニュアル：https://chro05.github.io/ap-yougo-anki/manual/ を見てください。',
    }

    css = (ROOT / 'src/style_base.css').read_text(encoding='utf-8') + (ROOT / 'src/style_ap.css').read_text(encoding='utf-8')
    js = (ROOT / 'src/app.js').read_text(encoding='utf-8')
    data = json.dumps(db, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    html = f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>応用情報技術者用語暗記アプリ</title>
<style>{css}</style></head><body>
<div id="app"></div>
<nav id="nav" aria-label="メインメニュー"></nav>
<script>
const DB={data};
{js}</script>
</body></html>
'''
    Path(out).write_text(html, encoding='utf-8')
    learn = [i for i in items if not i['h']]
    stat = {
        'カード': len(items), '学習カード': len(learn), 'グループ見出し': len(items) - len(learn),
        '★3': sum(i['r'] == 3 for i in learn), '★2': sum(i['r'] == 2 for i in learn),
        '★1': sum(i['r'] == 1 for i in learn), 'なし': sum(i['r'] == 0 for i in learn),
        '解説': n_ex, 'うち承認済み': sum(1 for i in items if i.get('l') and not i['u']),
        '大分類': len(big), '中分類': len(mid), '小分類': len(sub), 'サイズKB': round(len(html.encode()) / 1024),
    }
    return stat, warn


if __name__ == '__main__':
    if len(sys.argv) >= 4:
        p05, p06, out = sys.argv[1:4]
    else:
        p05, p06, out = ROOT / 'data/05_解説下書き.csv', ROOT / 'data/06_用語カード.csv', ROOT / 'index.html'
    figs = HERE / 'fig_override.json'
    fo = json.loads(figs.read_text(encoding='utf-8')) if figs.exists() else {}
    fo = {k: v for k, v in fo.items() if not k.startswith('_')}
    stat, warn = build(p05, p06, out, fo)
    print(json.dumps(stat, ensure_ascii=False))
    wpath = ROOT / 'data/build_warnings.txt'
    wpath.write_text('\n'.join(warn), encoding='utf-8')
    print(f'警告 {len(warn)} 件（data/build_warnings.txt）')
