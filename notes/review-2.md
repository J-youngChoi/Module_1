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
