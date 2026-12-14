# 문제 1 원인 분석 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 근거는 `notes/problems.md` · `harness/results/1/measure-repro.json` · `docs/rules-1.md` · 직접 읽은 코드다. 직접 실행해서 쿼리 목록을 뽑지는 않았다(아래 쿼리 5개의 분해는 코드 읽기로 맞춘 것이고, 측정값 5.00과 일치한다).

## 원인

상품마다 쿼리를 따로 날리는 N+1이다. 목록 뷰가 상품 쿼리 하나만 만들고(`catalog/views.py:29`), 행마다 템플릿이 관련 데이터를 다시 읽는다.

| 행마다 나가는 쿼리 | 어디서 | 근거 |
|---|---|---|
| 종류 이름 1개 | `product.category.name` — `select_related`가 없다 | `templates/catalog/product_list.html:20`, `catalog/views.py:29` |
| 재료 1개 | `Product.ingredient_names`가 `self.ingredients.order_by("name")`를 부른다 | `catalog/models.py:54`, `product_list.html:23` |
| 재고 1개 | `Product.stock_total`이 `self.stocks.filter(...).aggregate(...)`를 부른다 | `catalog/models.py:62`, `product_list.html:24` |
| 별점 2개 | `Product.rating_summary`가 `self.reviews.filter(...).aggregate(...)`를 부른다. 템플릿이 한 행에서 두 번 부른다(`== '리뷰 없음'` 비교 + 출력) | `catalog/models.py:68`, `product_list.html:27` |

- 행당 1 + 1 + 1 + 2 = 5개이고, 고정 쿼리 2개(상품 목록 1 + 종류 필터 `category_nav` 1)를 더한다. 종류를 고른 화면은 `get_object_or_404(Category)` 1개(`views.py:33`)가 더 든다.
  - 전체 `/products/` 600행: 5×600 + 2 = 3,002 → 측정 3,002 ✓
  - `?category=cake` 20행: 5×20 + 2 + 1 = 103 → 측정 103 ✓
  - `?category=bread` 120행: 5×120 + 2 + 1 = 603 → 측정 603 ✓
  - 재현 테스트(`/products/`): 상품 5개 5×5 + 2 = 27, 25개 5×25 + 2 = 127 → 테스트가 낸 값 27 · 127 ✓
  - 계산이 측정과 모두 맞으므로 위 네 곳이 원인이다. 이 계산은 코드 읽기와 측정값의 대조이고, 쿼리 로그를 직접 뽑아 본 것은 아니다.
- 템플릿 · 필터 · 컨텍스트 프로세서의 회원가 계산(`catalog/templatetags/member.py`, `catalog/context_processors.py`)은 DB를 읽지 않는다.

## 고칠 방법 두 가지

| | A. 뷰에서 미리 읽어 두고(`select_related` · `prefetch_related`) 모델 속성이 그것을 쓴다 | B. 뷰에서 집계(`annotate`)하고 템플릿이 그 값을 쓴다 |
|---|---|---|
| 바꿀 파일 | `catalog/views.py` · `catalog/models.py` | `catalog/views.py` · `templates/catalog/product_list.html` |
| 쿼리 수 | 고정 약 5개(상품 · 재료 · 재고 · 리뷰 · 종류 필터) | 재고 · 별점은 집계 1개, 재료는 어차피 `prefetch_related` 필요 |
| R3 · R4 · R5 계산 | 지금 모델 속성 코드를 그대로 쓴다(미리 읽은 값이 있으면 그것으로, 없으면 지금처럼 쿼리) | 템플릿에서 「3개까지 + 외 N개」 · 반올림(ROUND_HALF_UP) · 「리뷰 없음」을 다시 구현해야 한다 |
| 위험 | 상품 상세도 `rating_summary`를 쓴다 → 미리 읽은 값이 없을 때 지금과 같게 동작해야 한다 | 규칙을 두 곳에 적게 된다(R5 반올림이 어긋나기 쉽다: 업무 규칙 「용어」에 Python `round` 함정 명시). 같은 규칙이 모델 속성과 템플릿 두 곳에 남는다 |

바꾸는 파일 수는 A · B 모두 2개로 같다. 1개로 끝내는 방법은 없다: 템플릿이 부르는 `product.ingredient_names` · `stock_total` · `rating_summary`는 속성 안에서 매번 새 쿼리(`order_by` · `filter` · `aggregate`)를 보내서, 뷰에서 미리 읽어 봐야 속성이 그것을 쓰지 못한다(`models.py:54, 62, 68`). 속성은 setter가 없어서 뷰에서 같은 이름으로 값을 덮어쓸 수도 없다. 그래서 속성을 고치든(A) 템플릿이 속성을 안 쓰게 하든(B) 뷰 외에 한 파일이 더 필요하다.

**추천: A.** 파일 수가 같으면 화면(템플릿)을 건드리지 않는 쪽을 고른다 — 화면에 보이는 값은 그대로이고, 규칙 계산을 한 곳(모델 속성)에 두고, 뷰가 읽는 방식만 바꾼다. 미리 읽은 값은 그 요청 안에서만 쓰므로 화면 결과를 저장해 두지 않는다(제약 2) — 다음 요청에는 새로 읽는다(R7). 페이지도 나누지 않는다(제약 1).

- 재고는 영업 매장(`store__is_open=True`)만, 별점은 숨김이 아닌 리뷰(`is_hidden=False`)만 미리 읽는다 — 규칙 R4 · R5를 읽을 때 걸러야 한다.
- 재료는 이름 가나다순으로 읽어 둔다(R3).
- 캐시(`cache_page`, 저장소 캐시)로 푸는 것은 제약 2 위반이라 고르지 않았다.

## 바꿀 파일 · 건드리지 않을 파일

- 바꿀 파일: `catalog/views.py`(`product_list`) · `catalog/models.py`(`Product.ingredient_names` · `stock_total` · `rating_summary`)
- 건드리지 않을 파일:
  - `templates/catalog/product_list.html` — 속성 이름이 그대로라 바꿀 필요가 없다(방법 A).
  - `catalog/shop_views.py` · `templates/catalog/product_detail.html` — 상세 화면. 읽기만 한다.
  - `catalog/templatetags/` · `catalog/context_processors.py` — DB를 읽지 않는다.
  - `catalog/seeding.py` · `bakery/diagnostics.py` · `harness/` · `docs/` · 테스트 · 테스트 도구 — 정해진 금지 대상.
  - `reservations/` 전체 — 요청 3의 파일이다. `reservations/views.py:21`이 `Product`를 쓰지만 이 세 속성은 쓰지 않는다(읽기로 확인).

## 함께 영향받는 화면

- 상품 상세 `/products/<slug>/`: `Product.rating_summary`를 쓴다(`templates/catalog/product_detail.html:21`). 모델을 바꾸면 이 화면도 같은 코드를 지난다. 미리 읽은 값이 없을 때는 지금과 같은 쿼리로 동작해야 한다.
- 그 밖에 `ingredient_names` · `stock_total`을 쓰는 곳은 상품 목록뿐이다(`grep`으로 확인: `product_list.html:23, 24`).
- 홈 · 장바구니 · 주문 · 픽업 예약 화면은 이 세 속성을 쓰지 않는다(`grep` 결과에 없음).

## 영향을 받는 기능 (지킬 기능 후보)

| 기능 | 근거 | `notes/keep-1.md`에 있나 |
|---|---|---|
| R1 판매 중인 상품만 목록에 보인다 | `views.py:29`의 `is_active=True`가 바뀔 뷰 안에 있다 | 아직 없다(예시 1줄뿐) |
| R2 종류 순서 · 상품명 가나다순 | `views.py:29`의 `order_by` | 없다 |
| R3 재료 3개 + 「외 N개」 | `models.py:52-57` | 없다 |
| R4 영업 매장 재고 합 · 「품절」 | `models.py:59-63` | 예시 1줄(품절)만 있다 — 휴업 매장 제외는 아직 없다 |
| R5 별점(숨김 제외 · 반올림) · 「리뷰 없음」 | `models.py:65-72` — 목록과 상세 둘 다 | 없다 |
| R6 상품명 → 상세 링크 | `product_list.html:19` (바꾸지 않지만 같은 행을 만든다) | 없다 |
| R7 재고 · 리뷰 변경이 다음 요청에 바로 보인다 | 미리 읽는 방식을 쓰면 결과 재사용(캐시)이 생길 수 있는 곳 | 없다 |
| 종류를 고르면 그 종류 상품만 보인다 | `views.py:30-34` (같은 쿼리셋을 바꾼다) | R1~R7에 없다 → 「새 기능」 |

위 기능이 `notes/keep-1.md`에 거의 없다. 이 기능들도 테스트로 지켜야 한다(`CLAUDE.md` 「공통 규칙」).
