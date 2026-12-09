# 2026-12-09 추가 시험 : 서식 출력(장례 상담서 · 장례 일정표) · 가입증서 · 할인권 따로 발급 (e2e.py → e2e_settle.py 다음에 실행)
import asyncio, subprocess, re, os
from playwright.async_api import async_playwright
U='http://127.0.0.1:8790/'; OUT='/home/claude/mfapp/shots'
PSQL=['psql','-h','/tmp/mfpg','-p','5499','-U','postgres','-d','mf','-qAt','-c']
sql=lambda q: subprocess.run(PSQL+[q],capture_output=True,text=True).stdout.strip()
def pages(path):
    r=subprocess.run(['pdfinfo',path],capture_output=True,text=True).stdout
    m=re.search(r'Pages:\s+(\d+)',r); return int(m.group(1)) if m else -1
async def pdf(pg,name):
    await pg.evaluate("()=>{ const h=document.querySelector('#print-host'); h.className='cs'; h.innerHTML=document.querySelector('#dsh').innerHTML; }")
    await pg.emulate_media(media='print'); p=OUT+'/'+name+'.pdf'
    await pg.pdf(path=p,format='A4',print_background=True,margin={'top':'0','bottom':'0','left':'0','right':'0'})
    await pg.emulate_media(media='screen'); return pages(p)
async def doc(pg,h,name):
    await pg.goto(U+h); await pg.wait_for_selector('#dsh .page'); await pg.wait_for_timeout(900)
    info=await pg.evaluate("()=>({pg:document.querySelector('#d-pg').textContent,warn:document.querySelector('#d-warn').hidden?'':document.querySelector('#d-warn').textContent,tot:(document.querySelector('#dsh .tot')||{}).textContent||''})")
    await pg.screenshot(path=OUT+'/'+name+'.png',full_page=False)
    n=await pdf(pg,name); print('  ',h,info,'PDF',n,'쪽'); return info,n
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome'); errs=[]
        c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,service_workers='block',accept_downloads=True,permissions=['clipboard-read','clipboard-write'])
        await c.route('**/fonts.googleapis.com/**',lambda r:r.abort())
        pg=await c.new_page(); pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('dialog',lambda d:asyncio.ensure_future(d.accept()))
        await pg.goto(U); await pg.fill('#l-ph','010-1111-2222'); await pg.fill('#l-pw','pass1234'); await pg.click('#f-login button[type=submit]'); await pg.wait_for_timeout(1200)
        fid=sql("select id from public.mf_funeral order by id limit 1"); cid=sql("select id from public.mf_consult order by id limit 1")
        # 장례 상세 → 서식 단추
        await pg.goto(U+'#/f/'+fid); await pg.wait_for_selector('a[href="#/f/'+fid+'/cs"]'); print('  장례 상세 서식 단추 있음')
        await pg.goto(U+'#/f/'+fid+'/s'); await pg.wait_for_selector('#sheets .page'); await pg.wait_for_timeout(700)
        settle=await pg.inner_text('.big-total')
        info,n=await doc(pg,'#/f/'+fid+'/cs','40_cs_funeral')
        a=int(re.sub(r'\D','',settle)); t=re.sub(r'[^\d]','',info['tot']); t=int(t)*10000 if '만' in info['tot'] else int(t or 0)
        print('  상담서 합계',info['tot'],'· 정산서',settle,'→ 같음' if a==t else '→ 다름!!'); assert a==t and n==4 and not info['warn']
        info,n=await doc(pg,'#/f/'+fid+'/sc','41_sc_funeral'); assert n==1 and not info['warn']
        print('  일정표 보내기 단추:', 'd-share' if await pg.query_selector('#d-share') else '(공유 없음)', '· 글 복사', bool(await pg.query_selector('#d-copy')))
        info,n=await doc(pg,'#/p/cs?t=nob','42_cs_blank_nob'); assert n==4 and not info['warn']
        await pg.click('[data-dt=fam]'); await pg.wait_for_timeout(500); n=await pdf(pg,'43_cs_blank_fam'); print('   빈 가족장 PDF',n,'쪽'); assert n==4
        info,n=await doc(pg,'#/p/sc','44_sc_blank'); assert n==1 and not info['warn']
        info,n=await doc(pg,'#/c/'+cid+'/cs','45_cs_consult'); assert n==4 and not info['warn']
        await pg.goto(U+'#/forms'); await pg.wait_for_selector('.fm-b'); await pg.screenshot(path=OUT+'/46_forms.png',full_page=True)
        # 발급
        await pg.goto(U+'#/issue'); await pg.wait_for_selector('.iss-c'); await pg.screenshot(path=OUT+'/47_issue.png',full_page=True)
        await pg.goto(U+'#/k/new'); await pg.wait_for_selector('#kn2'); code=await pg.inner_text('#kc2'); print('  새 할인권 번호:',code)
        await pg.click('#kf button[type=submit]'); print('   빈 성함:', await pg.inner_text('#k-err'))
        await pg.fill('#kn2','이할인'); await pg.fill('#kp2','01077778888'); await pg.click('#kf button[type=submit]')
        await pg.wait_for_selector('#kcv'); await pg.wait_for_timeout(900)
        print('  등록:', sql("select code||' '||status||' '||client_name||' '||client_phone||' '||coalesce(consult_id::text,'-') from public.mf_coupon where code='%s'"%code))
        await pg.screenshot(path=OUT+'/48_coupon_view.png',full_page=True)
        async with pg.expect_download() as dl: await pg.click('#k-img')
        d=await dl.value; await d.save_as(OUT+'/49_coupon.png'); print('  할인권 이미지:', d.suggested_filename)
        await pg.click('#k-copy'); await pg.wait_for_timeout(300); print('  안내 글:', ' / '.join((await pg.evaluate('navigator.clipboard.readText()')).split('\n')[:5]))
        await pg.goto(U+'#/k'); await pg.wait_for_selector('#kl .li'); print('  할인권 목록 첫 줄 주소:', await pg.get_attribute('#kl .li','href'))
        await pg.goto(U+'#/c/new?cp=1'); await pg.wait_for_selector('[data-cpno]'); await pg.wait_for_timeout(300)
        print('  함께 발급: 제목', await pg.inner_text('.apptop h1'), '· 할인권', await pg.is_checked('[data-d=cp]'), await pg.input_value('[data-cpno]'))
        await pg.goto(U+'#/c/new?only=cert'); await pg.wait_for_selector('#c-nm'); print('  가입증서만: 할인권 체크', await pg.is_checked('[data-d=cp]'))
        # PC
        await pg.set_viewport_size({'width':1280,'height':900}); await pg.goto(U+'#/f/'+fid+'/cs'); await pg.wait_for_selector('#dsh .page'); await pg.wait_for_timeout(800)
        await pg.screenshot(path=OUT+'/50_pc_cs.png',full_page=False)
        await pg.goto(U+'#/f/'+fid+'/s'); await pg.wait_for_selector('#sheets .page'); await pg.wait_for_timeout(800); await pg.screenshot(path=OUT+'/51_pc_settle.png',full_page=False)
        print('  페이지 오류:', errs); await b.close()
asyncio.run(main())
