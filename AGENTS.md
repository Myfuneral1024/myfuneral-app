# 나만의장례 업무 앱 (app.myfuneral.co.kr) — Claude 작업 안내

사용자는 나만의장례(후불제 상조) 운영자다. 개발자가 아니다 → 쉬운 한국어, 전문용어 없이. 끝나면 바뀐 점만 짧게 + 「앱을 한 번 닫았다가 다시 열면 적용됩니다」.
홈페이지(www.myfuneral.co.kr, 저장소 `Myfuneral1024/myfuneral-site`)와는 **저장소 · 배포가 따로**다. 가격 · 상품 구성은 홈페이지와 늘 같아야 한다.

## 1. 구조
- 원본: `_src/src.html`(화면 · 스크립트 한 파일), `_src/build.py`, `_src/config.json`(수파베이스 주소 · 공개 키), `_src/myfuneral-app.sql`(서버), `_src/icons/`, `_src/logo_*.txt`, `_src/test/`.
- `python3 _src/build.py` → 저장소 맨 위에 `index.html` · `sw.js` · `manifest.webmanifest` · 아이콘 · `robots.txt`(검색 막음)를 만든다. **맨 위 파일은 직접 고치지 않는다.** `CNAME`(app.myfuneral.co.kr)은 지우지 않는다.
- `main` 에 올리면 GitHub Pages 로 1~2분 뒤 반영. 앱은 다음에 열 때 새 버전(sw.js 버전 = 빌드 시각).
- 시험 빌드: `python3 _src/build.py --out /tmp/mfapp-out --url http://127.0.0.1:8790 --key sb_publishable_test`.

## 2. 서버 (수파베이스)
- 조직 「나만의장례」(Pro, $25/월) · 프로젝트 `myfuneral-app` · 서울. 주소 `https://dgdksxnklktiijlfxhqk.supabase.co`, 공개 키 `sb_publishable_CsGe5WvYXHAybmkogJH0MA_SxVXTKrR`.
- **비밀 키(sb_secret_ · service_role) · DB 비밀번호는 받지도 넣지도 않는다** (build.py 가 막음).
- 프로젝트 만들 때 「Grant API access to new tables automatically」 끔 · 「Enable RLS automatically」 켬. Authentication → Email 「Confirm email」 끔(가입 메일 없음). Site URL `https://app.myfuneral.co.kr`.
- SQL 을 바꾸면 사용자에게 `_src/myfuneral-app.sql` 전체를 SQL Editor 에 붙여 넣고 Run 해 달라고 한다 (여러 번 실행해도 됨). 바꾸기 전에 로컬 PostgreSQL 16 에서 두 번 실행 + `test/sql_test.py`.
- 표는 RLS + `revoke` 로 막고 `mf_` 함수로만 읽고 쓴다(앱은 `/rest/v1/rpc` 만 씀). `mf__` 도움 함수 · `mf_on_signup` · `mf_set_admin` 은 앱에서 못 부른다. 표: `mf_hq` 본부 · `mf_team` 팀 · `mf_staff` 직원(admin 본사 · head 본부장 · leader 팀장 · member 팀원 / pending · active · stopped) · `mf_consult` 사전 상담(증서 `MF-G-…`) · `mf_coupon` 할인권 · `mf_funeral` 장례(`MF-F-…`, 자세한 것은 `data` jsonb) · `mf_setting`(직인 · 입금 계좌) · `mf_log`.
- 로그인 아이디 = 휴대폰 번호 → 내부 이메일 `번호@staff.myfuneral.co.kr`. 처음 본사는 SQL Editor 에서 `select public.mf_set_admin('휴대폰번호');`.
- Claude 작업 환경에서는 supabase.co 접속이 막혀 있다 → 실제 서버 확인은 브라우저로.

## 3. 화면
홈(가입자 찾기 · 진행 중인 장례 · 최근 상담) / 상담(적기 · 가입증서 그림 · 문자 · 할인권 자동 번호) / 장례(접수 · 일정 · 비용 · 정산서 `#/f/:id/s`) / 할인권(조회 · 등록 · 무효) / 관리(승인 · 직원 · 본부 · 팀 · 회사 설정) / 내 정보.

## 4. 가격 (홈페이지와 같게 · 2026-12-08)
- 무빈소장 139 · 가족장 199만 원(화장), 매장 159 · 219(매장용 관 +10 · 궁중대렴 +10). 필수 항목(장례지도사 · 입관지도사 · 관 · 입관용품)은 금액 없이 「필수」, 묶음 `CORE={nob:64,fam:79}`, `CORE_BUR=10` 은 합계에만. 관은 오동나무관과의 차액만.
- 장의 차량 기본 = **장의버스 (왕복)** 40 (`BASE` car `'v3'`), 리무진으로 바꿔도 같은 금액, 둘 다 `v4` 80, 스타리아 · 카니발 30.
- 접객 도우미 = **장례 기간 동안 ○명 (○시간)**, 1명 10시간 12만 원, 가족장 기본 2명. `staff` 는 `[인원, 0]` 한 칸만 쓴다(`stfN` · `stfTxt`).
- 정산서 그리기 `SD` · 그림 `pageCanvas` 는 홈페이지 관리자 메뉴(`_src/admin` settle · `parts/pagecanvas.js`)와 **같은 코드**(늘 A4 한 장). 한쪽을 고치면 다른 쪽도.
- 홈페이지 가격을 바꾸면 여기 `PRICE` · `PROD` · `BASE` · `SUP` · `CPD` 도 고친다.

## 5. 시험
로컬 PostgreSQL 16(`/tmp/mfpg`, 포트 5499, db `mf`) + `test/supabase_shim.sql` → SQL 두 번 → `test/sql_test.py` → `test/mock_server.py 8790 /tmp/mfapp-out` → `test/e2e.py` → `test/e2e_settle.py` → `test/w320.py`(320 · 360 · 1280). 캡처는 `/home/claude/mfapp/shots`. 정산서 그림은 눈으로 본다.

## 6. 기록
- 2026-11-23 첫 판(홈페이지 저장소 `_src/app/` 에서 만듦, 공개 전).
- 2026-12-09 이 저장소로 옮김 · 주소 app.myfuneral.co.kr · 수파베이스 연결 · 가격을 12-08 판(장의버스 기본 · 도우미 장례 기간 동안 · 정산서 한 장)으로 맞춤.
