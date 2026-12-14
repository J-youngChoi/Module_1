# 문제 2 코드 리뷰 — review-diff

리뷰 범위: `baseline-2` ~ 수정 직후 작업 트리. 이 대화를 모르는 리뷰어(Explore)가 `git diff baseline-2` · `git status` · `check.py 2`를 직접 실행해 확인했다.

## 결론

필수 수정 없음. 승인한 바꿀 파일 4개만 코드가 바뀌었고, 영향 범위의 8개 기능과 재현 테스트(C1 · G1 · G2)가 모두 통과한다.

## 확인

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바꿀 파일 4개만 바뀜 | 맞음 | `catalog/templatetags/member.py` · `catalog/shop_views.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` |
| 범위 | 테스트 · 검증 도구 · 설정값 | 그대로 | `bakery/settings.py:69`가 `{"basic": 0, "gold": 10}`(제약 3) |
| 기능 | 영향 범위 8개 기능 | 통과 | `check.py 2`: 회귀 5/5, 재현 3/3, `test_2_ids.py` 3/3 |
| 요청 | 다섯 화면이 한 규칙 · 설정만 바꾸면 따라감 | 충족 | 설정 참조 1곳(`member.py:15`) · 하드코딩 0곳, 15%일 때 5/5 |
| 규칙 | P1 일반 등급 정가 | 지킴 | `member.py:25-26` 할인율 0이면 정가 그대로 |
| 규칙 | P2 · P3 · P4 | 지킴 | 버림 한 함수로 통합, 줄 금액 = 단가 × 수량, 배너는 `member_discount_rate` |

## 지적

| 구분 | 파일:줄 | 지적 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `catalog/context_processors.py:13` · `catalog/templatetags/member.py:15` | 알 수 없는 등급이면 `MEMBER_DISCOUNT_RATES[tier]`가 KeyError를 낸다. 전에는 장바구니 · 주문이 일반처럼 처리했다. 화면으로는 `TIERS` 값만 세션에 들어가 도달할 수 없다(오래된 · 직접 만든 세션은 추측). | 필요하면 `.get(tier, 0)`으로 바꾼다. 지금 상태도 규칙(P1~P4)은 어기지 않는다. |
| 참고 | `notes/FEATURE_MAP.md` | 바꿀 파일 4개 밖의 문서가 바뀌었다(「공통 규칙」의 매핑 갱신). 내용은 정확하다. | 조치 없음 |
| 참고 | `catalog/templatetags/member.py:13-30` | 계산 함수가 `templatetags`에 있고 뷰가 가져다 쓴다. 승인한 방안 B와 같다. | 이름이 어색하면 나중에 `catalog/pricing.py`로 옮기는 정리를 따로 한다 |

# 두 번째 리뷰 — code-review (`baseline-2` ~ `fixed-2`)

CLAUDE.md 「이번 작업」에서 고른 code-review의 두 축(Standards · Spec)을 서브에이전트가 직접 수행했다(검사 명령은 돌리지 않고 코드와 문서만 읽음). 지적은 가설이라 이 코드에서 직접 읽어 확인한 것만 「확인」으로 적었다.

## 결론

필수 수정 없음(Spec 0건 · Standards 0건).

- Spec: 상세(`catalog/shop_views.py:50`) · 장바구니(`:96`) · 주문(`:115`) · 목록 필터(`catalog/templatetags/member.py:33`)가 모두 `unit_price`를 부른다. 반올림과 `0.9` 하드코딩이 사라졌고, 설정 접근은 `member.py:15` 한 곳뿐이다(확인).
- Standards: 제약 3 · 4와 「바꿀 파일」 4개 일치, 테스트 값에 맞춘 분기 없음(확인).

## 참고

| 파일:줄 | 지적 | 확인 |
|---|---|---|
| `catalog/templatetags/member.py:1-5` · `catalog/context_processors.py:1` | 모듈 설명이 낡았다(「목록 표의 회원가 칸에 쓰는 필터」 · 할인율을 넘기는 것이 빠짐) | 확인 |
| `member.py:30-33` | `member_price` 필터가 `unit_price`를 그대로 부르기만 한다. 템플릿 등록에 필요하고 화면 구성 유지(제약 4)와 맞아 둬도 된다 | 확인 |
| `shop_views.py:7` · `context_processors.py:3` | 뷰가 템플릿태그 모듈을 import한다. 방안 B로 승인한 결정이라 위반은 아니다 | 확인 |
| `member.py:24-25` | 조건이 「등급이 일반인가」가 아니라 「할인율이 0인가」다. 골드 할인율을 0으로 두면 골드도 버림을 안 한다. 업무 규칙에 해당 경우가 없다 | 추측 |
| `shop_views.py` `show_member_price` 부근 | 등급을 읽는 중복은 수정 전부터 있었다(이번 diff가 만든 것이 아님) | 확인 |
