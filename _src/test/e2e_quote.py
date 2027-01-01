# 2026-12-27 전체 금액 계산 (/q) 시험 — 서버 없이(가짜 응답). python3 test/e2e_quote.py <시험 빌드 폴더> <캡처 폴더> [pretendard 패키지 폴더]
import asyncio, json, sys, os
from playwright.async_api import async_playwright
R, OUT = sys.argv[1], sys.argv[2]; PF = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(OUT, exist_ok=True); U = 'http://127.0.0.1:8790/'
ME = {'id':1,'name':'시험','role':'admin','status':'active','perm':{},'pending':0}
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); errs = []
        for w in (320, 390, 1280):
            c = await b.new_context(viewport={'width':w,'height':844}, device_scale_factor=2 if w < 1000 else 1, service_workers='block', accept_downloads=True, permissions=['clipboard-read','clipboard-write'])
            async def h(r):
                u = r.request.url
                if '/rest/v1/rpc/' in u: await r.fulfill(json=ME if u.endswith('mf_whoami') else ({} if u.endswith('mf_settings') or u.endswith('mf_dash') else []))
                elif u.startswith(U):
                    f = os.path.join(R, u[len(U):].split('?')[0].split('#')[0] or 'index.html'); await (r.fulfill(path=f) if os.path.isfile(f) else r.fulfill(status=404))
                elif PF and 'pretendard@' in u: await r.fulfill(path=os.path.join(PF, u.split('pretendard@1.3.9/')[1]), headers={'access-control-allow-origin':'*'})
                else: await r.abort()
            await c.route('**/*', h)
            await c.add_init_script("localStorage.setItem('mfa-session',JSON.stringify({a:'x',r:'y',e:9999999999}))")
            g = await c.new_page(); g.on('pageerror', lambda e: errs.append(str(e)))
            await g.goto(U + '#/q'); await g.wait_for_selector('#q-img'); T = lambda: g.inner_text('#bar b')
            assert await T() == '5,767,000원', await T()
            over = await g.evaluate("document.documentElement.scrollWidth-innerWidth"); assert over <= 0, (w, over)
            await g.screenshot(path=f'{OUT}/q_{w}.png', full_page=True)
            if w != 390: continue
            await g.click('#q-copy'); print(await g.evaluate('navigator.clipboard.readText()'))
            async def pages(n):
                await g.click('#q-img'); await g.wait_for_selector('#qi-d:not([disabled])', timeout=20000)
                bad = await g.evaluate("[...document.querySelectorAll('.qt')].map(q=>{const s=q.getBoundingClientRect().width/1080,f=q.querySelector('.ft').getBoundingClientRect();return [Math.round((q.getBoundingClientRect().bottom-f.bottom)/s),[...q.querySelectorAll('.w')].filter(e=>e.scrollWidth>e.clientWidth+1).length]})")
                print(n, '아래 여백·넘침', bad); assert all(x[0] >= 40 and x[1] == 0 for x in bad)
                d = []; g.on('download', lambda x: d.append(x)); await g.click('#qi-d'); await g.wait_for_timeout(2500)
                assert len(d) == 3; 
                for i, x in enumerate(d): await x.save_as(f'{OUT}/{n}_{i+1}.png')
                print([x.suggested_filename for x in d]); await g.screenshot(path=f'{OUT}/q_sheet_{n}.png'); await g.click('#qi-x')
            await pages('fam')
            for v, x in ((0, 6547000), (20, 6235000), (30, 6079000), (100, 4987000)):
                await g.click(f'[data-dc="{v}"]'); assert await T() == f'{x:,}원', (v, await T())
                assert await g.evaluate("[...document.querySelectorAll('[data-dc]:checked')].map(e=>e.dataset.dc)") == [str(v)]
            await pages('free')
            await g.click('[data-dc="50"]'); await g.click('[data-r="VIP1호"]'); assert await T() == f'{5767000+780000:,}원', await T()
            assert await g.evaluate("document.querySelectorAll('[data-r]:checked').length") == 1
            await g.click('[data-r="8호실"]'); await g.click('#q-h'); await g.wait_for_timeout(300); await g.screenshot(path=f'{OUT}/q_halls.png')
            await g.fill('#qh-q', '동래봉생'); await g.click('.q-hl'); assert await T() == '5,767,000원'
            # 공개 요금만 있는 곳(제물 84만 : 초제 15 + 성복제 30 + 발인제 30 + 상식 3회) · 요금 없는 곳
            await g.click('#q-h'); await g.fill('#qh-q', '합천고려'); await g.click('.q-hl')
            assert await T() == f'{1990000+1400000+160000+250000+840000+811800:,}원', await T()
            await pages('open'); await g.screenshot(path=f'{OUT}/q_open.png', full_page=True)
            await g.click('#q-h'); await g.wait_for_timeout(300); await g.click('[data-k=sido][data-v="부산"]'); await g.screenshot(path=f'{OUT}/q_halls.png'); await g.fill('#qh-q', '동산병원'); await g.click('.q-hl')
            await g.click('#q-img'); assert await g.query_selector('.qt') is None
            for k, v in dict(room=500000, rest=100000, ipgwan=200000).items(): await g.fill(f'[data-f={k}]', str(v)); await g.press(f'[data-f={k}]', 'Tab')
            assert await T() == f'{1990000+1000000+200000+200000+850000+510000:,}원', await T()
            await g.fill('[data-m=food]', '800000'); await g.press('[data-m=food]', 'Tab'); assert await T() == f'{4240000+800000:,}원'
            await pages('none'); await g.screenshot(path=f'{OUT}/q_none.png', full_page=True)
            assert await g.evaluate("document.documentElement.scrollWidth-innerWidth") <= 0
            # 공개 요금 + 제물 품목 체크 (대동병원 : 6호실 65만 · 중간 등급 기본상 30 + 성복제 30 + 발인제 40 + 상식 3회)
            await g.click('#q-h'); await g.fill('#qh-q', '대동병원'); await g.click('.q-hl')
            assert await T() == f'{1990000+1300000+300000+250000+200000+1000000+90000+974500:,}원', await T()
            rl = lambda a, b: g.locator('.q-rl', has_text=a).filter(has_text=b).locator('input')
            await rl('발인제', '上').check(); assert await T() == f'{6104500+500000:,}원', await T()
            await rl('발인제', '中').uncheck(); assert await T() == f'{6104500+100000:,}원', await T()
            await g.click('[data-rs][data-v="1"]'); assert await T() == f'{6204500+30000:,}원', await T()
            await g.click('[data-od] summary'); await rl('산신제', '포장').check(); assert await T() == f'{6234500+100000:,}원', await T()
            assert await g.evaluate("document.querySelector('[data-od]').open")
            await pages('open2'); await g.screenshot(path=f'{OUT}/q_open2.png', full_page=True)
            await g.click('#q-h'); await g.fill('#qh-q', '해운대백'); await g.click('.q-hl'); print('해운대백', await T())
            await g.click('#q-h'); await g.fill('#qh-q', '동래봉생'); await g.click('.q-hl'); assert await T() == '5,767,000원', await T()
            # 품목 수량 직접 입력 (해운대백병원 : 밥 1,200원 × 50)
            await g.click('#q-h'); await g.fill('#qh-q', '해운대백'); await g.click('.q-hl'); a = int((await T()).replace(',', '')[:-1])
            await g.click('[data-it=food]'); await g.click('.sheet [data-clear]'); await g.fill('.sheet [data-o="0"]', '50'); assert await g.inner_text('#q-is') == '60,000원'; await g.click('.sheet [data-ok]')
            assert await T() == f'{a-715000+60000:,}원', await T(); await g.click('#q-h'); await g.fill('#qh-q', '동래봉생'); await g.click('.q-hl')
            # 품목 선택 : 소주 10 + 맥주 10 = 53,000 / 생수 5 → 합계 바뀜
            await g.click('[data-it=liquor]')
            for i in (0, 1):
                for _ in range(20): await g.click(f'.sheet [data-i="{i}"][data-v="1"]')
            await g.screenshot(path=f'{OUT}/q_items.png'); await g.click('.sheet [data-ok]')
            assert await T() == '5,820,000원', await T()
            await g.click('[data-c=sup]'); await g.click('[data-c=cp]'); assert await T() == '5,520,000원', await T()
            await pages('disc')
            await g.click('[data-s=guests][data-v="1"]'); print('60명', await T())   # 음식 1,086,000 · 음료 83,000 · 주류는 고른 품목 그대로
            assert await T() == f'{5520000+181000+14000:,}원'
            await g.fill('[data-m=shop]', '200000'); await g.press('[data-m=shop]', 'Tab'); assert await T() == f'{5715000+70000:,}원'
            await g.click('[data-c=sup]'); await g.click('[data-c=cp]')
            await g.click('[data-g=prod][data-v=nob]'); assert await T() == f'{1390000+150000+350000:,}원', await T()
            await pages('nob'); await g.screenshot(path=f'{OUT}/q_nob.png', full_page=True)
        print('페이지 오류', errs); assert not errs
        await b.close()
asyncio.run(main())
