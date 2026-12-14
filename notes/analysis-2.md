# 문제 2 원인 분석 — 골드 회원가가 화면마다 다르다

문제 2 담당(analyze-cause 절차)의 보고를 메인 대화가 옮겨 적었다. 코드는 고치지 않았다. 추천안 · 영향 범위의 정본은 `harness/CONTRACT-2.md` 「문제 기록」이다.

## 원인

회원가 계산이 화면마다 따로 적혀 있고 서로 다르다.

| 화면 | 계산 | 근거 |
|---|---|---|
| 목록 | 설정의 할인율로 `정가 × (100 − 할인율) // 100`, 10원 미만 버림 | `catalog/templatetags/member.py:16-18`, `templates/catalog/product_list.html:22` |
| 상세 | 같은 식 | `catalog/shop_views.py:17-19`, `templates/catalog/product_detail.html:9` |
| 장바구니 | 설정을 읽지 않는다. `price * 0.9`를 10원 단위로 **반올림** | `catalog/shop_views.py:68-70` |
| 주문 | `int(price * 0.9) // 10 * 10`, 0.9를 코드에 적었다 | `catalog/shop_views.py:91-92` |
| 주문 완료 | 저장된 `OrderLine.unit_price`를 그대로 보여 준다(주문 계산을 따른다) | `templates/catalog/order_complete.html:12` |
| 헤더 배너 | 「골드 회원 10% 할인」을 글자로 적었다 | `templates/partials/header_extra.html:11` |

금액 검증: 4,350 × 0.9 = 3,915. 장바구니는 반올림이라 3,920원, 상세 · 목록 · 주문은 버림이라 3,910원이다 — 화면에서 본 두 금액이 이 계산으로 모두 나온다.

15%로 바꿀 곳: 하드코딩 3곳(`shop_views.py:70` · `shop_views.py:92` · `header_extra.html:11`) + 설정값 1곳(`bakery/settings.py:69`, 운영팀이 바꾼다 — 제약 3) = 측정의 4곳과 같다.

## 수정 방안 비교

- 방안 A: 새 파일 `catalog/pricing.py`에 계산 함수를 둔다. 바꿀 파일 5개(새 파일 포함).
- 방안 B(추천): 이미 있는 `catalog/templatetags/member.py`를 계산의 유일한 자리로 삼는다. 설정을 읽는 할인율과 단가 계산을 거기에 두고, 상세 · 장바구니 · 주문 뷰가 부른다. 컨텍스트 프로세서가 할인율을 템플릿에 넘겨 배너가 같은 값을 쓴다. 바꿀 파일 4개, 설정 참조 1곳 · 하드코딩 0곳, 반올림/버림 차이도 한 함수로 합쳐진다.

## 바꿀 파일 · 건드리지 않을 파일

- 바꿀 파일(4): `catalog/templatetags/member.py` · `catalog/shop_views.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html`
- 건드리지 않을 파일: `bakery/settings.py` · `templates/catalog/` 의 cart · order_complete · product_detail · product_list · `catalog/templatetags/bakery_format.py` · `catalog/models.py` · `catalog/urls.py` · `catalog/views.py` · `templates/base.html` · `reservations/`

## 공용 코드 — 문제 3과 겹치는 곳

- `templates/base.html:57`이 `partials/header_extra.html`을 include하고, `templates/reservations/new.html:1` · `done.html:1`이 `base.html`을 extends한다. 헤더 배너와 등급 선택 폼은 예약 화면에서도 실행된다.
- `catalog.context_processors.member`는 `bakery/settings.py:43`에 등록되어 모든 화면에 적용된다.
- 그래서 `header_extra.html` · `catalog/context_processors.py`는 「공용」이다(바뀌면 전체 테스트).

## 지킬 기능 후보

- 영향받는데 `notes/keep-2.md`에 없을 수 있는 기능: 헤더의 회원 등급 선택과 적용(예약 화면의 같은 헤더 포함). 테스트로 지켜야 한다.
