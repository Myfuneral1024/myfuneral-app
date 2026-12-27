# e하늘 자동 수집이 되는지 보는 시험 (부산 1쪽 · 동래봉생병원 1곳만)
import json, urllib.request
from playwright.sync_api import sync_playwright
B='https://www.15774129.go.kr'
try: print('robots', urllib.request.urlopen(B+'/robots.txt', timeout=20).read().decode('utf8','replace')[:1500])
except Exception as e: print('robots', e)
log=[]
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(locale='ko-KR')
    def f(r):
        if r.request.resource_type in('xhr','fetch','document'):
            try: t=r.text()
            except Exception as e: t=str(e)
            log.append(dict(u=r.url,m=r.request.method,post=r.request.post_data,s=r.status,ct=r.headers.get('content-type'),n=len(t),body=t[:6000]))
    g.on('response',f)
    r=g.goto(B+'/portal/esky/fnlfac/fac_list.do?menuId=M0001000100000000&searchFacGrp=TBC0700001',wait_until='networkidle'); print('list',r.status)
    g.get_by_role('combobox',name='시도선택').select_option(label='부산광역시'); g.wait_for_timeout(1500)
    g.get_by_role('button',name='검색',exact=True).last.click(); g.wait_for_timeout(3000); print('부산', g.locator('text=현재 페이지').first.inner_text())
    print(g.locator('li',has_text='동래봉생병원').last.evaluate('e=>e.outerHTML')[:3000])
    g.locator('li',has=g.get_by_role('link',name='가격정보')).filter(has_text='동래봉생병원').get_by_role('link',name='가격정보').first.click(); g.wait_for_timeout(5000)
    print(g.url, len(g.content()))
    b.close()
json.dump(log,open('probe.json','w'),ensure_ascii=False,indent=1)
