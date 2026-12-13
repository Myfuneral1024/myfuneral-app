# 나만의장례 업무 앱 (app.myfuneral.co.kr) — Claude 작업 안내

사용자는 나만의장례(후불제 상조) 운영자다. 개발자가 아니다 → 쉬운 한국어, 전문용어 없이. 끝나면 바뀐 점만 짧게 + 「앱을 한 번 닫았다가 다시 열면 적용됩니다」.
**고치기 전에 시안을 2개 이상** 보여 주고 사용자가 고른 뒤에 고쳐서 배포한다(2026-12-13 사용자 지시). 화면은 휴대폰 390px 캡처(PC도 바뀌면 1280px), 정산서 · 서식은 그림, 글은 문장 그대로 · 시안마다 차이점 한 줄 + 추천 하나 · 시안 단계에서는 `main` 에 올리지 않고 서버도 바꾸지 않는다. 고칠 방법이 하나뿐인 고장 수리만 예외(원인과 고칠 내용을 알리고 바로 고침).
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
- **SQL 적용 (2026-12-09 「항상 SQL 붙여넣기 하지 말고 클로드에서 즉각적으로」)**: 수파베이스 커넥터(claude.ai 커넥터 「Supabase」)가 연결돼 있으면 **Claude 가 직접** 적용한다 — 프로젝트 `myfuneral-app`(ref `dgdksxnklktiijlfxhqk`)에 `_src/myfuneral-app.sql` 전체를 실행(여러 번 실행해도 됨) → 함수가 생겼는지 확인 → 사용자에게는 결과만 알린다. 커넥터가 없을 때만 사용자에게 SQL Editor 붙여 넣기를 부탁한다. 다른 프로젝트(DW 등)는 건드리지 않는다. 바꾸기 전에 로컬 PostgreSQL 16 에서 두 번 실행 + `test/sql_test.py`.
- 표는 RLS + `revoke` 로 막고 `mf_` 함수로만 읽고 쓴다(앱은 `/rest/v1/rpc` 만 씀). `mf__` 도움 함수 · `mf_on_signup` · `mf_set_admin` 은 앱에서 못 부른다. 표: `mf_hq` 본부 · `mf_team` 팀 · `mf_staff` 직원(admin 본사 · head 본부장 · leader **선임팀장** · member **팀장** / pending · active · stopped) · `mf_consult` 사전 상담(증서 `MF-G-…`) · `mf_coupon` 할인권 · `mf_funeral` 장례(`MF-F-…`, 자세한 것은 `data` jsonb) · `mf_grave` 장지 상담(`MF-J-…`, 사전 상담과 연결 가능, kind bong · tree · flat · sea · und / status open · visit · done · cancel) · `mf_setting`(직인 · 입금 계좌) · `mf_log`.
- **조직 (2026-12-09 「본부만 설정하면 팀은 없어도 됨. 본부장 · 선임팀장 · 팀장(팀원)」)**: 팀을 두지 않는다. 본사 아래 본부만, 직급은 본부장 · 선임팀장 · 팀장(코드 head · leader · member 그대로, 화면 이름만 `ROLE`). 보는 범위 · 할 수 있는 일은 아래 **직급별 권한**을 따른다. 선임팀장도 본부 필수. `mf_team` 표 · `team_id` 칸은 남겨 두지만 쓰지 않는다(SQL 실행 때 직원 team_id 는 비우고 팀의 본부로 옮김). 운영 관리 메뉴는 본사와 「본부 직원 관리」 · 「가입 승인」 권한이 있는 직급만(`canAdmin`).
- **직급별 권한 (2026-12-09 「각 직급별로 권한도 다르게」)**: 본사가 앱 운영 관리 → 직급별 권한(`/a/perm`)에서 켜고 끈다 → `mf_setting` 'perm'(JSON, `mf_setting_set` 이 모르는 칸 · 잘못된 값을 버림). 권한 8개: view_hq 본부 기록 보기 · edit_hq 본부 기록 수정 · assign 담당자 지정 · settle 정산 완료 처리 · coupon 할인권 발급 · 등록 · void 할인권 무효 처리(자기 본부) · staff 본부 직원 관리(아래 직급 비밀번호 초기화) · approve 가입 승인(자기 본부 · 아래 직급으로). 기본값(`mf__perm_def` = 앱 `PERM_DEF`, 둘 다 고친다): 본부장 보기 · 수정 · 지정 · 정산 · 발급 · 직원 / 선임팀장 보기 · 정산 · 발급 / 팀장 정산 · 발급. 서버가 최종 판단(`mf__perm` · `mf__see` · `mf__edit` · `mf__rank`), 앱은 `can(k)` · `canEdit(rec)` 로 단추만 숨긴다. `mf_whoami` 가 내 권한(`perm`)을 준다. 본사는 늘 모두 가능.
- 로그인 아이디 = 휴대폰 번호 → 내부 이메일 `번호@staff.myfuneral.co.kr`. 처음 본사는 SQL Editor 에서 `select public.mf_set_admin('휴대폰번호');`.
- Claude 작업 환경에서는 supabase.co 접속이 막혀 있다 → 실제 서버 확인은 브라우저로.
- 서버 함수가 없으면(PGRST202 = SQL 을 아직 다시 실행 안 함) 앱은 「서버 설정이 아직 최신이 아닙니다…」를 띄운다. 그 밖의 영어 오류는 「요청을 처리하지 못했습니다… (오류 코드 ○○)」로 코드가 붙는다. 서버에 새 함수가 있는지는 브라우저로 `https://dgdksxnklktiijlfxhqk.supabase.co/rest/v1/rpc/함수이름?apikey=공개키` 를 열어 보면 된다 (PGRST202 = 없음, 42501 permission denied = 있음).

## 3. 화면 (2026-12-09 시안 B)
- 틀: **왼쪽 메뉴** — PC(1024px 이상)는 숯검정 사이드바 항상 표시(`body.has-side`, 폭 `--side`), 휴대폰은 위 줄 숯검정 + ☰ 로 왼쪽 서랍이 열림(`openMenu` · Esc · 바깥 누르면 닫힘). 하위 메뉴는 아코디언(`.m-kids` 0fr→1fr). 아래 탭 메뉴는 없앴다(`--nav:0`). `frame({title,back,wide})` · `menuDef()` 에서 메뉴를 고친다.
- 메뉴: 대시보드 `/` · 사전 상담(상담 내역 `/c` · 신규 상담 작성 `/c/new` · 가입증서 · 할인권 발급 `/issue` · 장지 상담 `/g` · 가입증서 발급 내역 `/c?s=active`) · 장례 관리(진행 중인 장례 · 장례 접수 · 정산서 발행 `/f?s=live&m=s` · 서식 출력 `/forms` · 정산 완료 내역) · 할인권 관리(할인권 발급 `/k/new` · 조회 · 등록 현황) · 운영 관리(본사: 가입 승인 · 직원 관리 · 조직 관리(본부만) · 직급별 권한 · 회사 설정 / 권한 받은 직급: 가입 승인 · 우리 본부 직원) · 아래 계정 정보 · 로그아웃.
- 대시보드: 날짜 · 「○○ 님, 안녕하십니까」 · 바로가기 · 숫자 카드(`mf_dash`: 진행 중인 장례 · 이번 달 사전 상담 · 가입 승인 대기(본사)/현장 답사 예정 · 이번 달 정산 완료, 실패하면 숨김) · 가입자 조회 · 목록 두 개.
- 장지 상담 `/g` · `/g/new?c=상담ID`(사전 상담에서 들어오면 고객 정보 채움) · `/g/:id` · `/g/:id/edit`: 01 상담 고객 · 02 희망 장지(종류 · 지역 · 예산 · 모실 분 수 · 종교 · 검토 중인 장지) · 03 현장 답사(날짜가 있으면 상태 「답사 예정」) · 04 메모 · 진행 상태 · 05 개인정보 동의. 「상담 내용 복사」로 고객 안내 글. 사전 상담 상세 아래에 「장지 상담」 칸.
- **서식 출력 (2026-12-09)**: 장례 상담서(A4 4장 `CSDOC`) · 장례 일정표(A4 1장 `SCDOC`). 장례 기록 `/f/:id/cs` · `/f/:id/sc`, 사전 상담 `/c/:id/cs`, 빈 서식 `/p/cs?t=fam|nob` · `/p/sc`, 모음 `/forms`. 칸 값 P 는 `pBlank` · `pFromFuneral` · `pFromConsult` 로 만든다. 상담서 모양 · 셈은 홈페이지 관리자 메뉴 「상담서 · 장례 계획서 만들기」(홈페이지 `_src/admin` consult.html 의 CS · .cs CSS)와 같다 — 한쪽을 고치면 다른 쪽도. 상담서 합계 = 앱 장례 비용 합계(유골함 · 거리 추가 · 기타 할인 포함, 시험에서 정산서 금액과 같은지 확인). 인쇄는 `#print-host` 에 class 를 바꿔 넣는다(정산서 `doc` · 서식 `cs`). 이미지 저장은 `pageCanvas`.
- 앱 머리줄 class 는 **`.apptop`** (예전 `.top` 은 서식 · 정산서의 `.top` 과 겹쳐 정산서 제목이 흰 글씨로 안 보였음 → 2026-12-09 이름 바꿈). 서식 안에서 쓰는 이름(.top · .brand · .kv · .dl)과 앱 이름이 겹치지 않게 한다.
- **가입증서 · 할인권 따로 발급 (2026-12-09)** `/issue`: 가입증서만 → `/c/new?only=cert`, 할인권만 → `/k/new`(성함 · 연락처 → 무작위 번호 `newCoupon()` → `mf_coupon_register`, 겹치면 번호를 바꿔 다시), 함께 → `/c/new?cp=1`(할인권 체크 · 번호 자동). 할인권 화면 `/k/v/:code`: 홈페이지 「할인권 이미지 저장」과 같은 그림(`drawCoupon` · `CP_RULES`) · 문자 · 카카오톡 전송 · 안내 글(채널 친구 추가 주소 포함). SQL 바뀜 없음.
- **말투 · 단어 (2026-12-09 「단어선택을 고급지게」)**: 앱의 모든 글은 합니다체(「저장되었습니다 · ~해 주십시오 · ~하시겠습니까?」, 서버 SQL 오류 문구도). 적기→작성, 고치기→수정, 보기→상세, 찾기→조회, 넣기→등록 · 입력, 바꾸기→변경, 지우기 · 빼기→삭제, 만들기→발급 · 등록, 이어 가기→전환, 내 정보→계정 정보, 끝남→완료, 돌아가신 때 · 곳→임종 일시 · 장소. 「~해요」 체로 되돌리지 않는다.

## 4. 가격 (홈페이지와 같게 · 2026-12-08)
- 무빈소장 139 · 가족장 199만 원(화장), 매장 159 · 219(매장용 관 +10 · 궁중대렴 +10). 필수 항목(장례지도사 · 입관지도사 · 관 · 입관용품)은 금액 없이 「필수」, 묶음 `CORE={nob:64,fam:79}`, `CORE_BUR=10` 은 합계에만. 관은 오동나무관과의 차액만.
- 장의 차량 기본 = **장의버스 (왕복)** 40 (`BASE` car `'v3'`), 리무진으로 바꿔도 같은 금액, 둘 다 `v4` 80, 스타리아 · 카니발 30.
- 접객 도우미 = **장례 기간 동안 ○명 (○시간)**, 1명 10시간 12만 원, 가족장 기본 2명. `staff` 는 `[인원, 0]` 한 칸만 쓴다(`stfN` · `stfTxt`).
- 정산서 그리기 `SD` · 그림 `pageCanvas` 는 홈페이지 관리자 메뉴(`_src/admin` settle · `parts/pagecanvas.js`)와 **같은 코드**(늘 A4 한 장). 한쪽을 고치면 다른 쪽도.
- 홈페이지 가격을 바꾸면 여기 `PRICE` · `PROD` · `BASE` · `SUP` · `CPD` 도 고친다.

## 5. 시험
로컬 PostgreSQL 16(`/tmp/mfpg`, 포트 5499, db `mf`) + `test/supabase_shim.sql` → SQL 두 번 → `test/sql_test.py` → (DB 비우기: `mf_log` · `mf_coupon` truncate, `mf_grave` · `mf_funeral` · `mf_consult` · `auth.users` · `mf_team` · `mf_hq` delete) → `test/mock_server.py 8790 /tmp/mfapp-out` → `test/e2e.py` → `test/e2e_settle.py` → `test/e2e_forms.py`(서식 PDF 쪽수 · 상담서 합계 = 정산서 금액 · 할인권 발급) → `test/e2e_perm.py`(직급별 권한 화면 · 메뉴 숨김) → `test/w320.py`(320 · 360 · 1280). 캡처는 `/home/claude/mfapp/shots`. 정산서 그림은 눈으로 본다.

## 6. 기록
- 2026-11-23 첫 판(홈페이지 저장소 `_src/app/` 에서 만듦, 공개 전).
- 2026-12-09 이 저장소로 옮김 · 주소 app.myfuneral.co.kr · 수파베이스 연결 · 가격을 12-08 판(장의버스 기본 · 도우미 장례 기간 동안 · 정산서 한 장)으로 맞춤.
- 2026-12-09 시안 B(왼쪽 메뉴 · 아코디언 · PC/휴대폰 따로) · 대시보드 · 장지 상담(`mf_grave`) · 합니다체 정리. SQL 바뀜 → 사용자가 SQL Editor 에서 다시 실행.
- 2026-12-09 서식 출력(장례 상담서 · 장례 일정표) · 가입증서 · 할인권 따로 발급 · 정산서 제목 안 보이던 것 고침(`.apptop`).
- 2026-12-09 팀 없이 본부만 · 직급 본부장 · 선임팀장 · 팀장. 선임팀장은 본인 담당만 봄(바꾸려면 `mf__see`). SQL 바뀜 → 사용자가 SQL Editor 에서 다시 실행.
- 2026-12-09 직급별 권한(본사가 앱에서 켜고 끔) · SQL 은 수파베이스 커넥터로 Claude 가 직접 적용하기로 함.
- 2026-12-09 말투 정리(사용자 지시: 「ㅇㅇ합니다 · ㅇㅇ할 수 있습니다 말고 간단명료하게」): 완료 알림은 「○○ 완료」, 안내 · 오류는 짧은 명령형 「~하세요」, 상태 · 빈 화면은 짧은 명사형(「등록된 상담 없음」), 확인 창 제목은 「로그아웃 확인」처럼 명사. 고객에게 보내는 글은 정중하게 두되 긴 문장은 끊는다. 서버 오류 문구도 같은 방식(SQL).
- 2026-12-09 정산서 시안 1(연회색 머리줄) 적용: 검은 띠(번호 · 표 머리 · 합계 머리 · 서명 머리 · 체크) → 연회색 `--d-head:#ecece8` + 검은 글씨. 문구 「…각 시설에 따로 내십니다」 · 「안내받은 계좌와 다르면 입금 전에 1661-4214로 확인해 주십시오」. 홈페이지 관리자 정산서도 같이 고침.
- 2026-12-13 「직급별 권한 수정이 안 됨」: 원인은 **서버에 12-09 16:14 · 16:32 판 SQL(본부만 · 직급별 권한)이 적용되지 않은 것**(브라우저로 확인: `mf__perm_def` · `mf__perms` PGRST202, `mf_dash` 42501). 옛 `mf_setting_set` 이 'perm' 을 「변경할 수 없는 설정입니다.」로 막았음. 로컬에서 bcfe527 판 + 팀 소속 직원 · 직인 · 계좌 → 최신 SQL 두 번 → 직원은 본부로 옮겨지고 설정은 남음, sql_test 통과. 앱: `mf_settings` 에 perm 이 없으면 권한 화면에 「서버 업데이트 필요」 안내 · 저장 막음. 처음엔 커넥터가 연결 미완료였다가 사용자가 연결 → **Claude 가 커넥터 execute_sql 로 적용 완료**(적용 전 · 후 직원 2 · 본부 5 · 상담 1 · 장례 1 그대로, `mf__perms` 42501 확인). 적용 방식: 파일 전체를 `do $mfrun$ declare s text := $mfsql$…$mfsql$; begin if md5(s) <> '파일 md5' then raise exception …; end if; execute s; end $mfrun$;` 로 감싸 보냄 — 옮겨 적은 글이 한 글자라도 다르면 아무것도 실행되지 않는다(로컬에서 틀린 사본은 막히고 맞는 사본은 원본과 함수 정의 md5 가 같음을 확인). 파일에 `$mfsql$` · `$mfrun$` 이 없어야 하고, 줄 끝 공백 · 탭이 없는지 먼저 본다. 시험 메모: sql_test 는 `mf_setting` 'perm' 을 지우지 않으니 직접 권한을 저장해 봤다면 지우고 돌린다. e2e.py 는 `/tmp/stamp.png`(직인 그림)가 있어야 한다.
- 2026-12-13 일하는 순서 변경(사용자 지시 「수정 전에 시안을 2개 이상」): 맨 위 규칙 참고. claude.ai 프로젝트 「나만의장례 앱」 지침 · 컨텍스트 문서도 같은 내용.
- 2026-12-10 「첫 견적이 끝 견적」 문구를 앱 전체에서 뺌(사용자 지시: 「가족들이 필요로 추가할 수도 있으니 굳이 긁어 부스럼」). 「부당한 추가 요금은 200% 돌려 드립니다」는 그대로. 가입증서 그림 · 문자 글, 장례 비용 복사 글, 정산서(SD) 약속 상자 · 글, 상담서 합계 줄. 홈페이지 관리자 메뉴도 같이 고침. 다시 넣지 않는다.
