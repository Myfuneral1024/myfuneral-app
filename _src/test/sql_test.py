# 로컬 PostgreSQL에서 SQL 권한 · 흐름 시험
import json, psycopg2, uuid, sys
DSN="host=/tmp/mfpg port=5499 user=postgres dbname=mf"
cx=psycopg2.connect(DSN); cx.autocommit=True; cur=cx.cursor()
cur.execute("truncate public.mf_log, public.mf_coupon restart identity cascade; delete from public.mf_grave; delete from public.mf_funeral; delete from public.mf_consult; delete from auth.users; delete from public.mf_team; delete from public.mf_hq;")
def signup(name, phone, wish=''):
    cur.execute("insert into auth.users(email, encrypted_password, raw_user_meta_data) values (%s, extensions.crypt('pw12345678', extensions.gen_salt('bf')), %s) returning id",
                (phone+'@staff.myfuneral.co.kr', json.dumps({'name':name,'phone':phone,'wish':wish})))
    return cur.fetchone()[0]
def call(uid, fn, *args, expect_err=None):
    c=cx.cursor()
    try:
        c.execute("begin"); c.execute("set local role authenticated")
        c.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(uid) if uid else '',))
        ph=','.join(['%s']*len(args))
        c.execute(f"select public.{fn}({ph})", [json.dumps(a) if isinstance(a,(dict,list)) else a for a in args])
        r=c.fetchone()[0]; c.execute("commit")
        if expect_err: print('  !! 오류가 나야 하는데 안 남:', fn, expect_err); sys.exit(1)
        return r
    except psycopg2.Error as e:
        c.execute("rollback"); msg=(e.diag.message_primary or str(e))
        if expect_err and expect_err in msg: return 'ERR:'+msg
        print('  !! 오류:', fn, msg); sys.exit(1)
ok=lambda t: print('  ✓', t)
boss=signup('대표','01011112222'); h1=signup('김본부','01022223333'); l1=signup('이팀장','01033334444'); m1=signup('박팀원','01044445555')
l2=signup('최팀장','01055556666'); h2=signup('정본부','01066667777'); x=signup('대기중','01077778888','서울 1팀')
call(boss,'mf_consult_list','',''  ,10, expect_err='본사 승인'); ok('승인 전에는 막힘')
cur.execute("select public.mf_set_admin('010-1111-2222')"); print('  ', cur.fetchone()[0])
w=call(boss,'mf_whoami'); assert w['role']=='admin' and w['pending']==6, w; ok('본사 지정 · 승인 대기 6명')
A=call(boss,'mf_save_hq',None,'서울본부',True); B=call(boss,'mf_save_hq',None,'부산본부',True)
call(boss,'mf_save_hq',None,'서울본부',True, expect_err='같은 이름'); ok('본부 이름 겹침 막음')
call(h1,'mf_save_hq',None,'몰래본부',True, expect_err='본사 승인')
call(boss,'mf_staff_set',h1,'head','active',A,None); call(boss,'mf_staff_set',l1,'leader','active',A,None)
call(boss,'mf_staff_set',m1,'member','active',A,None); call(boss,'mf_staff_set',l2,'leader','active',B,None)
call(boss,'mf_staff_set',h2,'head','active',B,None)
call(boss,'mf_staff_set',m1,'member','active',None,None, expect_err='본부를 선택'); ok('선임팀장 · 팀장도 본부 필수 (팀은 없음)')
call(h1,'mf_staff_set',m1,'member','stopped',A,None, expect_err='권한이 없습니다'); ok('본부장은 (기본) 승인 못 함')
call(boss,'mf_staff_set',boss,'member','active',A,None, expect_err='본사 계정이 하나는'); ok('마지막 본사 못 내림')
org=call(m1,'mf_org'); assert len(org)==2; ok('본부 목록')
sl=call(h1,'mf_staff_list'); assert {s['name'] for s in sl}=={'김본부','이팀장','박팀원'}, [s['name'] for s in sl]; ok('본부장은 자기 본부 직원만')
sl=call(l1,'mf_staff_list'); assert {s['name'] for s in sl}=={'이팀장'}; ok('선임팀장 · 팀장은 본인만')
cur.execute("select count(*) from public.mf_staff where team_id is not null"); assert cur.fetchone()[0]==0; ok('직원 팀 칸 비어 있음')
# 사전 상담
c=call(m1,'mf_consult_save',{'client_name':'홍길동','client_phone':'010-9999-0000','target_name':'김영희','relation':'어머니','product':'fam','burial':'cre',
  'discounts':[{'kind':'sup','name':'수급자 · 국가유공자','amount':200000},{'kind':'cp','name':'사전 상담 감사 할인권','amount':100000,'code':'MF-261120-ABCD'}],'consent':True})
assert c['cert_no'].startswith('MF-G-') and c['hq_id']==A and c['team_id'] is None; ok('상담 저장 · 증서 번호 '+c['cert_no'])
call(m1,'mf_consult_save',{'client_name':'무동의','consent':False}, expect_err='동의'); ok('동의 없으면 저장 안 됨')
for who,exp in [(m1,1),(l1,1),(h1,1),(boss,1),(l2,0),(h2,0)]:
    n=len(call(who,'mf_consult_list','','',50)); assert n==exp,(who,n)
ok('상담 보는 범위 (기본 권한): 담당 팀장 · 같은 본부 선임팀장 · 본부장 · 본사 보임, 다른 본부 안 보임')
call(l2,'mf_consult_get',c['id'], expect_err='찾지 못'); call(l1,'mf_consult_get',c['id']); ok('다른 본부는 상담 열기 막힘 · 같은 본부 선임팀장은 열람')
call(l1,'mf_consult_save',{'id':c['id'],'client_name':'홍길동','consent':True}, expect_err='수정할 권한'); ok('선임팀장은 (기본) 남의 상담 수정 못 함')
call(m1,'mf_consult_save',{'client_name':'넘김','consent':True,'owner_id':h1}, expect_err='지정 · 변경할 권한'); ok('팀장은 담당자 지정 못 함')
call(h1,'mf_consult_save',{'client_name':'다른본부로','consent':True,'owner_id':l2}, expect_err='변경할 수 없습니다'); ok('본부장도 다른 본부 직원에게는 못 넘김')
cx2=call(h1,'mf_consult_save',{'client_name':'본부장이 넘김','consent':True,'owner_id':m1}); assert cx2['owner_id']==m1; ok('본부장은 자기 본부 팀장에게 담당 지정')
f=call(h1,'mf_find','9999'); assert len(f)==1 and f[0]['kind']=='consult'; ok('가입자 찾기 (전화 뒷자리)')
assert call(l2,'mf_find','홍길동')==[]; ok('다른 본부는 찾기에 안 나옴')
# 장지 상담 (2026-12-09)
gv=call(m1,'mf_grave_save',{'client_name':'최수진','client_phone':'010-2345-6789','consult_id':c['id'],'kind':'bong','visit_on':'2026-12-13','status':'visit','consent':True,'data':{'region':'경기 남부','budget':'500만 원 이하','count':'two'}})
assert gv['grave_no'].startswith('MF-J-') and gv['cert_no']==c['cert_no'] and gv['data']['region']=='경기 남부' and gv['visit_on']=='2026-12-13'; ok('장지 상담 저장 · 사전 상담 연결 '+gv['grave_no'])
call(m1,'mf_grave_save',{'client_name':'무동의','consent':False}, expect_err='동의'); ok('장지 상담도 동의 없으면 저장 안 됨')
call(l2,'mf_grave_save',{'client_name':'남','consult_id':c['id'],'consent':True}, expect_err='사전 상담'); ok('다른 본부 상담에는 연결 못 함')
for who,exp in [(m1,1),(l1,1),(h1,1),(boss,1),(l2,0),(h2,0)]:
    n=len(call(who,'mf_grave_list','','',50,None)); assert n==exp,(who,n)
ok('장지 상담 보는 범위: 담당 · 본부장 · 본사 보임')
assert len(call(m1,'mf_grave_list','','',50,c['id']))==1 and len(call(m1,'mf_consult_list','','',50))==2 and len(call(m1,'mf_grave_list','경기','visit',50,None))==1; ok('장지 상담 목록 · 상담별 · 지역 찾기')
call(l2,'mf_grave_get',gv['id'], expect_err='찾지 못'); ok('다른 본부는 장지 상담 열기 막힘')
gv2=call(h1,'mf_grave_save',{'id':gv['id'],'client_name':'최수진','kind':'tree','status':'done','consent':True}); assert gv2['kind']=='tree' and gv2['status']=='done' and gv2['consult_id'] is None; ok('장지 상담 수정 (본부장)')
assert len(call(m1,'mf_log_list','grave:%d'%gv['id']))==2 and call(l2,'mf_log_list','grave:%d'%gv['id'])==[]; ok('장지 상담 기록 · 다른 본부는 기록도 안 보임')
d=call(boss,'mf_dash'); assert d['grave_m']==1 and d['pending']==1 and d['consult_m']>=1, d; ok('대시보드 숫자 '+json.dumps(d,ensure_ascii=False))
assert call(l2,'mf_dash')['grave_m']==0; ok('대시보드 숫자도 보는 범위 안에서만')
# 할인권
g=call(l2,'mf_coupon_get','mf-261120-abcd'); assert g['found'] and g['status']=='registered' and g['client_name']=='홍○○' and not g['visible']; ok('다른 본부도 할인권 상태 조회 (이름 가림)')
g=call(l2,'mf_coupon_get','MF-261120-ABCI'); assert not g['found'] and not g['format_ok']; ok('I 는 쓰지 않는 글자 → 형식 틀림')
g=call(l2,'mf_coupon_get','MF-991340-ABCD'); assert not g['format_ok']; ok('없는 날짜 → 형식 틀림')
call(l2,'mf_coupon_register','MF-261121-WXYZ','남궁','010-1212-3434'); call(l2,'mf_coupon_register','MF-261121-WXYZ','','', expect_err='이미 등록'); ok('할인권 등록 · 두 번 등록 막음')
call(m1,'mf_consult_save',{'client_name':'다른분','consent':True,'discounts':[{'kind':'cp','code':'MF-261121-WXYZ','amount':100000}]}, expect_err=None) if False else None
# 장례
fu=call(m1,'mf_funeral_save',{'consult_id':c['id'],'deceased_name':'김영희','chief_name':'홍길동','chief_phone':'010-9999-0000','start_on':'2026-11-23','total':1690000,'status':'open',
   'data':{'type':'fam','hall':'서울병원장례식장','discounts':[{'kind':'cp','code':'MF-261120-ABCD','amount':100000}]}})
assert fu['case_no'].startswith('MF-F-'); ok('장례 접수 '+fu['case_no'])
cc=call(m1,'mf_consult_get',c['id']); assert cc['status']=='done' and cc['funeral_id']==fu['id']; ok('가입증서 → 장례로 이어짐')
g=call(boss,'mf_coupon_get','MF-261120-ABCD'); assert g['status']=='used' and g['case_no']==fu['case_no']; ok('할인권 「쓰임」')
call(l1,'mf_funeral_save',{'deceased_name':'다른고인','data':{'discounts':[{'kind':'cp','code':'MF-261120-ABCD'}]}}, expect_err='이미 장례에'); ok('같은 할인권 두 번 사용 막음')
call(l1,'mf_funeral_save',{'deceased_name':'두장','data':{'discounts':[{'kind':'cp','code':'MF-261122-AAAA'},{'kind':'cp','code':'MF-261122-BBBB'}]}}, expect_err='한 장만'); ok('장례 한 번에 한 장')
call(h1,'mf_funeral_save',{'consult_id':c['id'],'deceased_name':'새장례','data':{}}, expect_err='이미 다른 장례'); ok('증서 하나는 장례 하나')
fu2=call(m1,'mf_funeral_save',{'id':fu['id'],'consult_id':c['id'],'deceased_name':'김영희','chief_name':'홍길동','total':1790000,'status':'done','data':{'type':'fam','discounts':[]}})
g=call(boss,'mf_coupon_get','MF-261120-ABCD'); assert g['status']=='registered' and g['funeral_id'] is None; ok('장례에서 할인권 빼면 다시 「등록」')
call(l2,'mf_funeral_get',fu['id'], expect_err='찾지 못'); ok('다른 본부는 장례 기록 못 봄')
assert len(call(h1,'mf_funeral_list','','live',50))==1; ok('본부장 장례 목록')
call(boss,'mf_coupon_void','MF-261121-WXYZ','중복 발급'); g=call(l2,'mf_coupon_get','MF-261121-WXYZ'); assert g['status']=='void'; ok('본사 할인권 무효')
# 정산 완료 권한 · 직급별 권한 바꾸기 (2026-12-09)
call(boss,'mf_setting_set','perm',json.dumps({'member':{'settle':False}}))
call(m1,'mf_funeral_save',{'id':fu['id'],'consult_id':c['id'],'deceased_name':'김영희','status':'settled','data':{'type':'fam'}}, expect_err='정산 완료'); ok('정산 완료 권한 끄면 팀장은 「정산 완료」 못 함')
call(h1,'mf_funeral_save',{'id':fu['id'],'consult_id':c['id'],'deceased_name':'김영희','chief_name':'홍길동','status':'settled','data':{'type':'fam'}}); ok('본부장은 정산 완료 처리')
w=call(m1,'mf_whoami'); assert w['perm']['settle'] is False and w['perm']['coupon'] is True and w['perm']['view_hq'] is False; ok('내 권한이 앱에 전달됨 '+json.dumps(w['perm']))
assert all(call(boss,'mf_whoami')['perm'].values()); ok('본사는 모든 권한')
call(h1,'mf_setting_set','perm','{}', expect_err='본사만'); call(boss,'mf_setting_set','perm','이상한글', expect_err='형식'); ok('권한표는 본사만 · 형식 확인')
call(boss,'mf_setting_set','perm',json.dumps({'leader':{'edit_hq':True,'hack':True,'void':'yes'},'admin':{'x':False},'member':{'coupon':False}}))
st=call(boss,'mf_settings')['perm']; assert st['leader']['edit_hq'] is True and 'hack' not in st['leader'] and st['leader']['void'] is False and 'admin' not in st and st['member']['settle'] is True; ok('모르는 칸 · 잘못된 값은 버리고 저장')
call(l1,'mf_consult_save',{'id':c['id'],'client_name':'홍길동','client_phone':'010-9999-0000','target_name':'김영희','relation':'어머니','product':'fam','burial':'cre','consent':True,
   'discounts':[{'kind':'sup','name':'수급자 · 국가유공자','amount':200000},{'kind':'cp','name':'사전 상담 감사 할인권','amount':100000,'code':'MF-261120-ABCD'}]}); ok('권한 켜면 선임팀장도 본부 상담 수정')
call(m1,'mf_coupon_register','MF-261125-QQQQ','','', expect_err='권한'); ok('할인권 발급 권한 끄면 팀장은 발급 못 함')
call(h1,'mf_coupon_void','MF-261121-WXYZ','', expect_err='권한'); call(boss,'mf_setting_set','perm',json.dumps({'head':{'void':True,'approve':True}}))
call(h1,'mf_coupon_void','MF-261121-WXYZ','', expect_err='다른 본부'); ok('무효 처리 권한 · 다른 본부 할인권은 못 함')
assert call(h1,'mf_whoami')['pending']==1 and any(s['status']=='pending' for s in call(h1,'mf_staff_list')); ok('승인 권한 받은 본부장은 승인 대기 보임')
call(h1,'mf_staff_set',x,'head','active',A,None, expect_err='아래 직급'); call(h1,'mf_staff_set',x,'member','active',B,None, expect_err='본인 본부'); call(h1,'mf_staff_set',l2,'member','active',A,None, expect_err='변경할 수 없습니다')
call(h1,'mf_staff_set',x,'member','active',A,None); assert call(x,'mf_whoami')['role']=='member'; ok('본부장이 자기 본부 팀장으로 가입 승인')
call(l1,'mf_staff_set',x,'member','stopped',A,None, expect_err='권한이 없습니다'); ok('선임팀장은 (기본) 승인 못 함')
call(boss,'mf_setting_set','perm','{}'); assert call(m1,'mf_whoami')['perm']['coupon'] is True; ok('권한표 비우면 기본값')
# 비밀번호
pw=call(boss,'mf_staff_reset_pw',m1); assert len(pw)==8; w=call(m1,'mf_whoami'); assert w['must_change_pw']; ok('비밀번호 초기화 → 다음에 새로 정함')
call(m1,'mf_change_pw','short', expect_err='8자'); call(m1,'mf_change_pw','newpass123'); assert not call(m1,'mf_whoami')['must_change_pw']; ok('비밀번호 바꿈')
call(h1,'mf_staff_reset_pw',l2, expect_err='초기화할 수 없는'); call(l1,'mf_staff_reset_pw',m1, expect_err='초기화할 수 없는'); assert len(call(h1,'mf_staff_reset_pw',m1))==8; ok('본부장은 자기 본부만 초기화 · 선임팀장은 못 함')
lg=call(m1,'mf_log_list','funeral:'+str(fu['id'])); assert len(lg)>=2; ok('누가 언제 기록 %d줄'%len(lg))
# 표 직접 읽기 · 아무나 부르기 막힘
c2=cx.cursor()
for sql,role in [("select * from public.mf_consult",'authenticated'),("select * from public.mf_grave",'authenticated'),("select public.mf_org()",'anon'),("select public.mf__me()",'authenticated'),("select public.mf_set_admin('1')",'authenticated')]:
    try:
        c2.execute("begin"); c2.execute(f"set local role {role}"); c2.execute(sql); print('  !! 막혀야 함:',sql); sys.exit(1)
    except psycopg2.Error as e: c2.execute("rollback")
ok('표 직접 읽기 · 도움 함수 · 본사 지정 함수는 앱에서 못 부름')
cur.execute("update public.mf_staff set status='stopped' where id=%s",(l2,)); call(l2,'mf_org', expect_err='중지된'); ok('정지된 계정 막힘')
print('모두 통과')
