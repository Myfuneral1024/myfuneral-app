# 2026-12-09 직급별 권한 화면 시험 (e2e.py → e2e_settle.py 다음)
import asyncio, subprocess
from playwright.async_api import async_playwright
U='http://127.0.0.1:8790/'; OUT='/home/claude/mfapp/shots'
sql=lambda q: subprocess.run(['psql','-h','/tmp/mfpg','-p','5499','-U','postgres','-d','mf','-qAt','-c',q],capture_output=True,text=True).stdout.strip()
async def login(b,ph):
    c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,service_workers='block')
    await c.route('**/fonts.googleapis.com/**',lambda r:r.abort()); p=await c.new_page(); p.on('pageerror',lambda e:ERR.append(str(e)))
    p.on('dialog',lambda d:asyncio.ensure_future(d.dismiss()))
    await p.goto(U); await p.fill('#l-ph',ph); await p.fill('#l-pw','pass1234'); await p.click('#f-login button[type=submit]'); await p.wait_for_selector('.dash-h'); return p
async def menu(p):
    await p.click('.mbtn'); await p.wait_for_timeout(400)
    t=await p.evaluate("()=>[...document.querySelectorAll('.side .m-kid, .side .m-top')].map(a=>a.textContent.trim()).join(' | ')")
    await p.keyboard.press('Escape'); await p.wait_for_timeout(300); return t
ERR=[]
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome')
        boss=await login(b,'010-1111-2222')
        await boss.goto(U+'#/a/perm'); await boss.wait_for_selector('.ptbl input'); await boss.wait_for_timeout(300)
        await boss.screenshot(path=OUT+'/60_perm.png',full_page=True)
        n=await boss.locator('.ptbl input').count(); print('  권한 칸', n, '개 (8 × 3)'); assert n==24
        # 팀장: 할인권 발급 끄기 · 선임팀장: 본부 기록 수정 켜면 본부 기록 보기도 켜짐
        await boss.uncheck('[data-pr=member][data-pk=coupon]'); await boss.check('[data-pr=leader][data-pk=edit_hq]')
        print('  선임팀장 본부 기록 보기 자동 켜짐:', await boss.is_checked('[data-pr=leader][data-pk=view_hq]'))
        await boss.click('#psave'); await boss.wait_for_timeout(700)
        print('  저장된 권한:', sql("select value from public.mf_setting where key='perm'")[:160])
        mem=await login(b,'010-4444-5555')
        print('  팀장 메뉴:', await menu(mem))
        await mem.goto(U+'#/k/new'); await mem.wait_for_timeout(600); print('  팀장 할인권 발급 화면:', (await mem.inner_text('#app main, main')).strip()[:40])
        await mem.goto(U+'#/issue'); await mem.wait_for_selector('.iss'); print('  발급 카드 수:', await mem.locator('.iss a.iss-c').count())
        head=await login(b,'010-2222-3333')
        print('  본부장 메뉴:', await menu(head))
        await head.goto(U+'#/a/staff'); await head.wait_for_selector('[data-sid]'); await head.screenshot(path=OUT+'/61_head_staff.png',full_page=True)
        await head.goto(U+'#/a/perm'); await head.wait_for_timeout(600); print('  본부장이 권한 화면 열면 →', head.url.split('#')[1])
        fid=sql("select id from public.mf_funeral order by id limit 1")
        await mem.goto(U+'#/f/'+fid); await mem.wait_for_timeout(800); print('  팀장 본인 장례: 수정 단추', await mem.locator('a[href="#/f/'+fid+'/edit"]').count())
        await boss.goto(U+'#/a/perm'); await boss.wait_for_selector('#pdef'); await boss.click('#pdef'); await boss.click('#psave'); await boss.wait_for_timeout(600)
        print('  기본값으로 되돌림:', sql("select value from public.mf_setting where key='perm'")[:80])
        print('  페이지 오류:', ERR); await b.close()
asyncio.run(main())
