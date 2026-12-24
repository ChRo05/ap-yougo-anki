"""操作マニュアル用の画面写真を撮る（赤い番号つき）。
使い方：python3 manual/shots.py  → manual/img/*.png
番号は、マニュアルの説明の番号と同じ。
"""
import asyncio
import json
import time
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / 'manual' / 'img'
IMG.mkdir(parents=True, exist_ok=True)

MARK = """(list)=>{document.querySelectorAll('.mkr').forEach(e=>e.remove());
list.forEach(([sel,n,dx,dy])=>{const el=document.querySelector(sel);if(!el)return;const r=el.getBoundingClientRect();
const m=document.createElement('div');m.className='mkr';m.textContent=n;
m.style.cssText=`position:absolute;z-index:99;left:${r.left+window.scrollX+(dx||-6)}px;top:${r.top+window.scrollY+(dy||-10)}px;width:26px;height:26px;border-radius:50%;background:#C62828;color:#fff;font:bold 15px/26px sans-serif;text-align:center;letter-spacing:0;box-shadow:0 0 0 2px #fff`;
document.body.appendChild(m)})}"""

# 学習ログが空にならないよう、7日分の記録を入れておく（写真用の見本の記録）
def demo_state(keys):
    now = int(time.time() * 1000)
    day = 86400000
    days = {}
    for i, n in enumerate([5, 10, 0, 5, 15, 10, 5]):
        t = time.localtime((now - (6 - i) * day) / 1000)
        if n:
            days[time.strftime('%Y-%m-%d', t)] = {'n': n, 'ok': max(0, n - 2), 'sec': n * 25}
    cards = {}
    for j, k in enumerate(keys):
        cards[k] = {'i': 3 if j % 3 else 1, 'e': 2.3, 'n': 2, 'due': now + day * (3 if j % 3 else 1)}
        if j % 7 == 0:
            cards[k].update({'w': True, 'wOk': 0})
        if j % 11 == 0:
            cards[k].update({'cleared': True})
    return {'cards': cards, 'days': days, 'set': {'ruby': 'tap', 'theme': '', 'sound': False, 'vib': False, 'star': 0}}


async def main():
    html = (ROOT / 'index.html').as_uri()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, color_scheme='light')
        pg = await ctx.new_page()
        await pg.goto(html)
        keys = await pg.evaluate("LEARN.filter(i=>i.r>0).slice(60,160).map(i=>i.k)")
        await pg.evaluate("s=>{localStorage.setItem('ap-terms-v1',JSON.stringify(s))}", demo_state(keys))
        await pg.reload()

        async def shot(name, marks, full=False):
            if full:  # 縦に長い写真では、下のメニューが途中に重ならないようにする
                await pg.evaluate("document.querySelector('#nav').style.position='static'")
            await pg.evaluate(MARK, marks)
            await pg.wait_for_timeout(120)
            await pg.screenshot(path=str(IMG / f'{name}.png'), full_page=full)
            await pg.evaluate("document.querySelectorAll('.mkr').forEach(e=>e.remove())")
            await pg.evaluate("document.querySelector('#nav').style.position=''")

        await shot('01_home', [['.filter', 1], ['[data-act="quiz"]', 2], ['[data-act="cards"]', 3], ['nav', 4, 6, -14]])
        # クイズ
        await pg.click('[data-act="quiz"]')
        await shot('02_quiz', [['.qtext', 1], ['.opts', 2]])
        right = await pg.evaluate("sess.opts.findIndex(o=>o.k===sess.list[0].k)")
        await pg.click(f'[data-opt="{right}"]')
        await shot('03_quiz_answer', [['.opts .good', 1], ['.fb .ai', 2], ['[data-act="unsure"]', 3], ['[data-act="next"]', 4]], full=True)
        await pg.click('[data-act="quit"]')
        # カード（解説あり）。「AI点検済み」の印を説明するため、まだ承認していない語のうち★の多い語を出す
        await pg.click('[data-act="cards"]')
        await pg.evaluate("sess.list[0]=LEARN.filter(i=>i.l&&i.u).sort((a,b)=>b.r-a.r||b.c-a.c)[0];render()")
        await shot('04_card_front', [['#card .stars', 1, -8, -12], ['.term', 2]])
        await pg.click('#card')
        await shot('05_card_back', [['#card .badge', 1, -30, -8], ['.one', 2], ['.fig', 3], ['.grades', 4]], full=True)
        await pg.click('[data-act="quit"]')
        # カード（解説なし）
        await pg.click('[data-act="star"][data-v="1"]')
        await pg.click('[data-act="cards"]')
        await pg.click('#card')
        await shot('06_card_back_pos', [['.fig', 1], ['.note', 2], ['.meta', 3]], full=True)
        await pg.click('[data-act="quit"]')
        await pg.click('[data-act="star"][data-v="0"]')
        # ジャンル
        await pg.click('nav [data-go="genre"]')
        await shot('07_genre', [['.filter', 1], ['.list [data-go="sub"]', 2]])
        await pg.click('[data-go="sub"][data-p="5"]')
        await pg.locator('[data-go="leaf"]', has_text='システム監査').first.click()
        await shot('08_leaf', [['[data-act="quiz"]', 1], ['.terms', 2]])
        # 弱点・ログ・設定
        await pg.goto(html)
        await pg.click('nav [data-go="weak"]')
        await shot('09_weak', [['.today', 1], ['[data-act="weak"]', 2], ['[data-act="weakcards"]', 3]])
        await pg.click('nav [data-go="log"]')
        await shot('10_log', [['.tiles', 1], ['.starrow', 2], ['.chart', 3]], full=True)
        await pg.click('nav [data-go="home"]')
        await pg.click('[data-go="settings"]')
        await shot('11_settings', [['#sRuby', 1, -30, -6], ['[data-act="copy"]', 2], ['[data-act="restore"]', 3]])
        await pg.evaluate("localStorage.clear()")
        await b.close()
    print('ok', sorted(x.name for x in IMG.glob('*.png')))

asyncio.run(main())
