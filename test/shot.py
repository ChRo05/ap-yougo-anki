"""全画面を操作してスクリーンショットを撮り、コンソールのエラーを集める。
使い方：python3 tests/shot.py アプリ.html 出力フォルダ [dark]
"""
import sys, asyncio
from pathlib import Path
from playwright.async_api import async_playwright

html, outdir = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
dark = len(sys.argv) > 3 and sys.argv[3] == 'dark'
outdir.mkdir(parents=True, exist_ok=True)


async def main():
    errs = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                  color_scheme='dark' if dark else 'light', has_touch=False)
        pg = await ctx.new_page()
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto(html.as_uri())
        sfx = '_dark' if dark else ''

        async def shot(name, full=False):
            await pg.wait_for_timeout(150)
            await pg.screenshot(path=str(outdir / f'{name}{sfx}.png'), full_page=full)

        await shot('01_home')
        # クイズ
        await pg.click('text=5問クイズを始める')
        await shot('02_quiz_q')
        await pg.click('[data-opt="0"]')
        await shot('03_quiz_a', True)
        for _ in range(6):
            nxt = pg.locator('[data-act="next"]')
            if await nxt.count():
                await nxt.click()
            opt = pg.locator('[data-opt="1"]')
            if await opt.count() and await opt.is_enabled():
                await opt.click()
        await shot('04_quiz_result')
        await pg.click('[data-go="home"]')
        # カード
        await pg.click('text=カードで覚える')
        await shot('05_card_front')
        await pg.click('#card')
        await shot('06_card_back', True)
        await pg.click('[data-grade="1"]')
        await pg.click('#card')
        await shot('07_card_back2', True)
        await pg.click('[data-act="quit"]')
        # ジャンル
        await pg.click('nav [data-go="genre"]')
        await shot('08_genre', True)
        await pg.click('[data-go="sub"]')
        await shot('09_sub', True)
        await pg.locator('[data-go="leaf"]').first.click()
        await shot('10_leaf', True)
        # 弱点・ログ・設定
        await pg.click('nav [data-go="weak"]')
        await shot('11_weak', True)
        await pg.click('nav [data-go="log"]')
        await shot('12_log', True)
        await pg.click('nav [data-go="home"]')
        await pg.click('[data-go="settings"]')
        await shot('13_settings', True)
        # ★の絞り込み
        await pg.click('[data-go="home"]')
        await pg.click('[data-act="star"][data-v="2"]')
        await shot('14_home_star2')
        await b.close()
    print('errors:', errs)

asyncio.run(main())
