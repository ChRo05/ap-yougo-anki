"""解説がある語のカード裏を全部撮る（図と文の確認用）。使い方：python3 test/cards50.py 出力フォルダ [dark]"""
import sys, asyncio
from pathlib import Path
from playwright.async_api import async_playwright
ROOT = Path(__file__).resolve().parent.parent
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
dark = len(sys.argv) > 2 and sys.argv[2] == 'dark'
async def main():
    errs = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=1, color_scheme='dark' if dark else 'light')
        pg.on('pageerror', lambda e: errs.append(str(e)))
        await pg.goto((ROOT / 'index.html').as_uri())
        ids = await pg.evaluate("LEARN.filter(i=>i.l).map(i=>i.k)")
        for k in ids:
            await pg.evaluate("k=>{sess={type:'cards',list:[byK.get(k)],i:0,flip:true,t0:Date.now(),ok:0,n:0,done:false};view='cards';render()}", k)
            await pg.screenshot(path=str(out / f'{k}.png'), full_page=True)
        await b.close()
    print(len(ids), 'errors:', errs)
asyncio.run(main())
