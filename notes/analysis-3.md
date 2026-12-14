# 문제 3 원인 분석 — 받으면 안 되는 픽업 예약이 들어온다

문제 3 담당(analyze-cause 절차)의 보고를 메인 대화가 옮겨 적었다. 코드는 고치지 않았다. 추천안 · 영향 범위의 정본은 `harness/CONTRACT-3.md` 「문제 기록」이다.

## 결론

두 증상은 **서로 다른 원인 두 개**이고, 둘 다 `reservations/views.py`의 `reservation_new` 안에 있다.

## 원인 1 — 휴무 요일 번호 체계 불일치 (월요일 받아짐 · 일요일 거절)

- `reservations/views.py:51`: `int(pickup_date.strftime("%w")) == setting.closed_weekday`
  - `%w`는 일=0, 월=1 … 토=6이다.
  - `closed_weekday`는 월=0 … 일=6이다(`reservations/models.py:14` help_text, `:18` label).
- 월요일 12-07은 1 != 0이라 휴무가 아닌 것으로 보여 나머지 검사를 지나 「예약 완료」가 나온다. 일요일 12-06은 0 == 0이라 휴무로 보고, 문구는 `WEEKDAYS[closed_weekday]`(`:52`)에서 만들어져 「선택한 날(월요일)은 본점 휴무일입니다.」가 나온다.

## 원인 2 — 하루 한도가 같은 시각의 예약만 더한다

- `reservations/views.py:65-68`: `Reservation.objects.filter(store=store, product=product, pickup_at=pickup_at)` — `pickup_at`이 완전히 같은 예약만 합산한다.
- 12-02 11:00에 10개가 있어도 12:00에 3개를 넣으면 already=0이라 0+3 ≤ 12로 `:69` 검사를 지나 「예약 완료」가 나온다. 시각만 바꾸면 20개까지 받아진다.
- 한도 값은 `DailyCapacity`(`models.py:21`)에서 읽고 없으면 `RESERVATION_DEFAULT_DAILY_LIMIT`(20)을 쓴다 — 그 부분은 문제가 없다.
- 1단계 재현 다섯 줄(3개 다름 · 2개 같음)과 모두 맞는다.

## 수정 방안 비교

- 방법 A(추천): `reservations/views.py` 한 파일만 수정한다. 휴무 비교는 월=0 체계인 `pickup_date.weekday()`로, 기존 예약 합계는 「같은 매장 · 같은 상품 · 서울 시각 기준 같은 날」의 수량 합으로 바꾼다. 저장은 UTC라 08:00 서울 예약이 UTC로는 전날이므로(`status.py:18-19` 주석) 날짜 비교를 UTC로 하면 안 된다. 우선순위 순서 · 문구 · 저장 · 알림은 건드리지 않는다.
- 방법 B: 규칙 판단을 새 모듈로 뽑는다. 파일이 2개로 늘고, 옮기면서 판단 순서(제약 1)와 문구(제약 3)가 어긋날 위험이 있다. 이번 증상에는 필요 없다.
- `status.py`의 `daily_status()`를 합계에 재사용하는 안은 버렸다. 화면 표시용이라고 스스로 밝히고(`status.py:1-5`) 전체 예약을 파이썬에서 더한다.

## 바꿀 파일 · 영향 범위

- 바꿀 파일(1): `reservations/views.py`
- 건드리지 않을 파일: `reservations/status.py` · `models.py` · `urls.py` · `seeding.py` · `bakery/settings.py` · `bakery/diagnostics.py` · 예약 템플릿(`new.html` · `_status.html` · `done.html`) · `base.html` · `partials/` · `catalog/` 전체 · `docs/` · `harness/` · 테스트 폴더
- `reservation_new`를 부르는 곳은 `reservations/urls.py:8` 한 곳뿐이다. 같은 함수가 거절 안내 · 예약 완료 · 입력 오류 화면을 모두 그린다(`views.py:47-84`).
- 「예약 현황」 표(`status.py:15-40`, `_status.html`)는 코드를 바꾸지 않는다. 저장되는 예약이 달라져 월요일 행 · 한도 초과 행이 새로 생기지 않게 된다.
- 예약 화면은 `base.html:55,57`이 넣는 공용 템플릿(`partials/nav_extra.html` · `partials/header_extra.html`)을 함께 그린다. 이 템플릿은 문제 2 파일이고 문제 3 수정과 무관하다.

## 지킬 기능 후보

- 지킬 기능 표의 OK · RP2 · RP3 · RP4 · RP5 · RP6 · PRIO와 재현 C1 · C2. 나머지 규칙은 코드를 바꾸지 않지만 같은 `if/elif` 사슬(`views.py:47-70`) 안이라 회귀로 지킨다.
- `notes/keep-3.md`에 없는 영향 기능: 「예약 현황」 표(새 기능) — 체크리스트에 ★ 줄로 더하는 것을 권한다.
