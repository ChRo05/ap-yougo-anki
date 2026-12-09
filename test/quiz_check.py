"""5問クイズの選択肢を全部の解説語で200回ずつ作り、決まりどおりかを確かめる。使い方：python3 test/quiz_check.py"""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright
ROOT = Path(__file__).resolve().parent.parent
JS = """()=>{const bad=[];let n=0;
for(const it of LEARN.filter(i=>i.l)){for(let r=0;r<200;r++){const o=options(it);n++;
 if(o.length!==4)bad.push([it.p,'数',o.length]);
 if(o.filter(x=>x.k===it.k).length!==1)bad.push([it.p,'正解の数']);
 for(const x of o){if(x.k===it.k)continue;
  if(x.h)bad.push([it.p,'見出し',x.p]);
  if((it.pa||[]).includes(x.k)||(it.ch||[]).includes(x.k)||(it.rl||[]).includes(x.k))bad.push([it.p,'親子関連',x.p]);
  if(x.p.includes(it.p)||it.p.includes(x.p))bad.push([it.p,'名前が重なる',x.p]);}
 if(new Set(o.map(x=>x.p)).size!==4)bad.push([it.p,'同じ名前']);}}
return {n,bad:bad.slice(0,10),nbad:bad.length}}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto((ROOT / 'index.html').as_uri())
        print(await pg.evaluate(JS))
        # 5問クイズを1セット通す（全部正解）→ 結果画面と記録
        await pg.click('[data-act="quiz"]')
        for _ in range(5):
            i = await pg.evaluate("sess.opts.findIndex(o=>o.k===sess.list[sess.i].k)")
            await pg.click(f'[data-opt="{i}"]'); await pg.click('[data-act="next"]')
        print('result:', await pg.inner_text('.today'))
        print('saved cards:', await pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('ap-terms-v1')).cards).length"))
        await b.close()
asyncio.run(main())
