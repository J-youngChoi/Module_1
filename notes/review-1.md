# 문제 1 코드 리뷰 — review-diff (이 대화를 모르는 서브에이전트, Explore)

근거: `git diff baseline-1` · `git status` · `check.py 1` 출력. 서브에이전트가 돌려준 결과를 저장했다(`measure.py` 화면 시간 측정은 하지 않았다).

## 결론

필수 수정 없음.

## 확인한 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바꾼 파일 | `catalog/models.py` · `catalog/views.py` 두 개만 — 「바꿀 파일」과 같다 | `git diff baseline-1 --stat` |
| 범위 | 테스트 · `harness/` · 템플릿 · `docs/` | 변경 없음 | 같은 출력 |
| 범위 | 테스트 값에 맞춘 분기나 상수 | 없음(일반적인 코드) | diff |
| 기능 | 회귀 테스트 | 9개 중 9개 통과(R1~R8 · C1), 테스트 없는 기능 0개 | `check.py 1` |
| 기능 | 재현 테스트 G1 | 1개 중 1개 통과 | 같은 출력 |
| 기능 | 상품 상세 | 미리 읽은 값이 없으면 원래 쿼리 경로로 돌아간다. 별점 테스트 통과 | `catalog/shop_views.py:15`, `test_r5_detail_shows_same_rating` |
| 요청 | 완료 조건 · 제약 1 | 쿼리 수가 상품 수와 무관, 페이지 나누기 없음 | G1 · C1 통과 |
| 요청 | 제약 2 · R7 | 캐시 · 저장 코드 없음. 미리 읽은 값은 요청마다 새 인스턴스에만 붙는다 | R7 테스트 통과 |

## 지적

| 구분 | 파일:줄 | 지적 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `catalog/models.py`의 세 속성 | `prefetched_*`가 있으면 그 값을 믿는다. 나중에 다른 뷰가 같은 이름으로 필터 없이 미리 읽으면 조용히 틀린 값이 나온다. 지금은 `product_list` 한 곳뿐이다 | 조치 불필요. 다른 뷰에서 재사용할 때만 주의 |
| 참고 | `catalog/views.py`의 미리 읽기 | 재고 · 리뷰 행을 메모리로 읽어 합산한다. 쿼리 수는 고정이지만 상품이 아주 많아지면 전송량은 늘어난다. 대량 시간은 리뷰어가 측정하지 않았다(추측) | 조치 불필요 |
| 참고 | 작업 트리 | git의 LF → CRLF 경고는 줄바꿈 설정이다 | 조치 불필요 |

## 뮤테이션 결과 (고친 뒤 코드, `mutate.py 1`)

`=> 문제 1 — 6개 중 5개 잡았다`. 놓친 것: `closed-store-stock`.

- 원인: 이 뮤테이션은 `catalog/models.py`의 `store__is_open=True`를 바꾼다(`harness/problems/p1_product_list.py:107`). 수정 뒤 목록의 영업 매장 필터는 `catalog/views.py`의 미리 읽기로 옮겨졌고, `models.py`에 남은 것은 미리 읽지 않았을 때의 대비 경로라 어느 화면도 지나지 않는다.
- 결정: `baseline-1` 태그가 이미 있어 테스트를 고치지 않고 그대로 둔다(참여자 결정). `views.py` 쪽에 같은 버그를 넣어 `test_r4_sum_open_stores_only`가 잡는지는 직접 확인하지 않았다(추측).

## 2차 리뷰 — 교안 4단계 절차(plan mode · 권한 줄 · 작업 둘)로 다시 수정한 뒤 (`review-diff` 스킬, fork)

수정 코드는 앞선 커밋 `d169182`와 같다(`git diff HEAD` 비어 있음). 작업 1은 `catalog/models.py`, 작업 2는 `catalog/views.py`, 작업마다 `check.py 1`을 돌렸다(작업 1 뒤 회귀 9/9 · G1 실패, 작업 2 뒤 회귀 9/9 · G1 통과).

**결론: 필수 수정 없음.**

| 구분 | 파일:줄 | 지적 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `catalog/models.py:51-84` · `catalog/views.py:29-38` | 별점 칸의 `rating_summary`를 템플릿이 한 행에 두 번 부르지만 미리 읽은 데이터로 메모리에서 계산해 추가 쿼리가 없다 | 조치 불필요 |
| 참고 | git 인덱스 | 되돌리려고 쓴 `git checkout baseline-1 -- 파일`이 인덱스에 수정 전 내용을 올려 `git status`가 `MM`으로 나왔다 | `git restore --staged`로 인덱스를 `HEAD`에 맞췄다(처리 완료) |
| 참고 | `notes/problems.md` · `.claude/skills/*` | 추적되지 않은 파일과 수정된 메모. 이번 범위가 아니다 | 문제 1 커밋과 섞지 않는다 |
