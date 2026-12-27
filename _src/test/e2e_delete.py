# 2026-12-27 장례 · 가입증서 · 할인권 삭제 화면 시험 (본사만) — e2e_perm.py 다음에 돌린다. 기록을 새로 만들어 그것만 지운다.
import asyncio, json, subprocess
from playwright.async_api import async_playwright
U='http://127.0.0.1:8790/'
def sql(q):
    r=subprocess.run(['psql','-h','/tmp/mfpg','-p','5499','-U','postgres','-d','mf','-qAt','-c',q],capture_output=True,text=True); assert r.returncode==0,r.stderr; return r.stdout.strip().split('\n')[-1]
def call(uid,fn,arg): return json.loads(sql("select set_config('request.jwt.claim.sub','%s',false); select public.%s('%s'::jsonb)"%(uid,fn,json.dumps(arg,ensure_ascii=False))))
ERR=[]
async def login(b,ph):
    c=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True,service_workers='block')
    await c.route('**/fonts.googleapis.com/**',lambda r:r.abort()); p=await c.new_page(); p.on('pageerror',lambda e:ERR.append(str(e)))
    await p.goto(U); await p.fill('#l-ph',ph); await p.fill('#l-pw','pass1234'); await p.click('#f-login button[type=submit]'); await p.wait_for_selector('.dash-h'); return p
async def wipe(p,h,no=False):
    await p.goto(U+h); await p.wait_for_selector('#b-del'); await p.click('#b-del'); t=await p.inner_text('.sheet'); print('  확인 창:',' / '.join(x for x in t.split('\n') if x.strip()))
    if no: await p.click('.sheet [data-x]'); return ''
    await p.click('.sheet [data-ok]'); await p.wait_for_selector('#toast:not([hidden])'); r=await p.inner_text('#toast'); await p.wait_for_timeout(500); print('  →',r,p.url.split('#')[1]); return r
async def main():
    boss_id=sql("select id from public.mf_staff where role='admin' and status='active' limit 1"); mem_id=sql("select id from public.mf_staff where role='member' and status='active' and phone like '%4444%' limit 1")
    cp=[{'kind':'cp','name':'사전 상담 감사 할인권','amount':100000,'code':'MF-261126-EEEE'}]
    c=call(mem_id,'mf_consult_save',{'client_name':'삭제시험','client_phone':'010-0000-0001','product':'nob','burial':'cre','consent':True,'discounts':cp})
    f=call(mem_id,'mf_funeral_save',{'consult_id':c['id'],'deceased_name':'삭제고인','chief_name':'삭제상주','status':'settled','data':{'type':'nob','bur':'cre','discounts':cp}})
    cnt=lambda: tuple(int(sql('select count(*) from public.mf_'+t)) for t in ('funeral','consult','coupon')); n=cnt()
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome')
        boss,mem=await asyncio.gather(login(b,'010-1111-2222'),login(b,'010-4444-5555'))
        for h in ('#/f/%d'%f['id'],'#/c/%d'%c['id'],'#/k/v/MF-261126-EEEE'):
            await mem.goto(U+h); await mem.wait_for_selector('#view .sec'); await mem.wait_for_timeout(500); assert await mem.locator('#b-del').count()==0,h
        print('  담당 팀장에게는 삭제 단추 없음')
        await boss.goto(U+'#/k/v/MF-261126-EEEE'); await boss.wait_for_selector('#b-del'); await boss.click('#b-del'); assert '먼저 빼세요' in await boss.inner_text('#toast') and await boss.locator('.sheet').count()==0 and cnt()==n; print('  장례에 쓴 할인권은 안내만')
        await wipe(boss,'#/f/%d'%f['id'],no=True); assert cnt()==n; print('  취소하면 그대로')
        assert '삭제 완료' in await wipe(boss,'#/f/%d'%f['id']) and boss.url.endswith('#/f?s=settled')
        assert sql("select status from public.mf_consult where id=%d"%c['id'])=='active' and sql("select status from public.mf_coupon where code='MF-261126-EEEE'")=='registered'
        assert '삭제 완료' in await wipe(boss,'#/k/v/MF-261126-EEEE') and sql("select jsonb_array_length(discounts) from public.mf_consult where id=%d"%c['id'])=='0'
        assert '삭제 완료' in await wipe(boss,'#/c/%d'%c['id']) and '삭제시험' not in await boss.inner_text('#view')
        assert cnt()==(n[0]-1,n[1]-1,n[2]-1),(n,cnt()); assert not ERR,ERR; print('모두 통과'); await b.close()
asyncio.run(main())
