# 기능–코드–테스트 매핑

고친 파일에서 다시 돌릴 테스트를 바로 찾는 표다. 한 행 = 기능 하나. 기능 ID · 테스트 ID 규칙은 `CLAUDE.md` 「이름 규칙」, 선별 규칙은 「공통 규칙」을 따른다.

- 코드 칸: `파일:함수`. 모든 화면이 실행하는 코드에는 「공용」을 붙인다 — 바뀌면 전체를 돌린다.
- 테스트 칸: `테스트 ID → 테스트 이름 · 테스트 이름`. 여러 테스트 ID는 `;`로 나눈다. 테스트 전 기능은 비워 둔다(ID 검사는 건너뛴다).
- 문제 2 · 3 행은 2단계 분석 뒤 메인 대화가 적고, 테스트 칸은 3단계 뒤에 채운다. 4단계 수정이 바뀐 파일을 고쳐 적는다.
- 이 표를 `catalog/tests/ids.py`(ID 검사)가 읽는다. 열 순서와 `|` 구분을 바꾸지 않는다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_only_active_products · test_r1_no_active_products_message | CONTRACT-1 R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list | T-CATALOG-002-FUNC-001 → test_r2_order_category_then_name · test_r2_category_order_beats_name_order | CONTRACT-1 R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_not_shortened · test_r3_four_ingredients_shortened · test_r3_five_ingredients_shortened · test_r3_no_ingredients_blank | CONTRACT-1 R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total | T-CATALOG-004-FUNC-001 → test_r4_sum_open_stores_only · test_r4_only_closed_store_is_soldout · test_r4_one_in_stock · test_r4_no_stock_rows_is_soldout · test_r4_stock_not_inflated_by_reviews | CONTRACT-1 R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary | T-CATALOG-005-FUNC-001 → test_r5_hidden_excluded_and_half_up · test_r5_average_rounds_down · test_r5_single_review · test_r5_only_hidden_is_no_review · test_r5_no_reviews · test_r5_detail_shows_same_rating | CONTRACT-1 R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | catalog/views.py:product_list | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | CONTRACT-1 R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list | T-CATALOG-007-FUNC-001 → test_r7_stock_change_visible_next_request · test_r7_review_change_visible_next_request | CONTRACT-1 R7 |
| F-CATALOG-008 | 종류를 고르면 그 종류의 상품만 보인다 | catalog/views.py:product_list | T-CATALOG-008-FUNC-001 → test_r8_category_filter · test_r8_category_filter_excludes_inactive | CONTRACT-1 R8 |
| F-CATALOG-009 | 판매 중인 상품이 한 화면에 모두 보인다 | catalog/views.py:product_list | T-CATALOG-009-FUNC-001 → test_c1_all_products_on_one_page | CONTRACT-1 C1 |
| F-CATALOG-010 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list | T-CATALOG-010-REG-001 → test_g1_query_count_independent_of_product_count | CONTRACT-1 G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보이고, 헤더 배너가 없다 | catalog/shop_views.py:product_detail · cart_view · order_create, catalog/templatetags/member.py:unit_price · member_price | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price_everywhere · test_p1_basic_three_items_line_and_no_banner · test_p1_gold_same_product_is_discounted_on_list_and_detail | CONTRACT-2 P1 |
| F-PRICING-002 | 골드 회원가는 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/templatetags/member.py:unit_price · discount_rate · member_price, catalog/shop_views.py:product_detail · cart_view · order_create | T-PRICING-002-FUNC-001 → test_p2_floor_with_tail_4350 · test_p2_no_tail_5000 · test_p2_floor_not_round_2990 | CONTRACT-2 P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view · order_create | T-PRICING-003-FUNC-001 → test_p3_order_line_is_unit_times_quantity · test_p3_cart_line_and_total_gold_5000 · test_p3_order_total_sums_lines | CONTRACT-2 P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | 공용: templates/partials/header_extra.html, catalog/context_processors.py:member(member_discount_rate) | T-PRICING-004-FUNC-001 → test_p4_banner_matches_rate_gold_10 · test_p4_banner_on_every_screen | CONTRACT-2 P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/shop_views.py:product_detail · cart_view · order_create | T-PRICING-005-REG-001 → test_c1_cart_unit_equals_detail_price · test_c1_cart_total_equals_order_total | CONTRACT-2 C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | 공용: catalog/templatetags/member.py, catalog/shop_views.py, templates/partials/header_extra.html, catalog/context_processors.py | T-PRICING-006-REG-001 → test_g1_all_screens_follow_setting_15 | CONTRACT-2 G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고 화면 코드에 숫자를 적지 않는다 | catalog/templatetags/member.py, catalog/shop_views.py, templates/partials/header_extra.html | T-PRICING-007-REG-001 → test_g2_setting_read_once_no_hardcoded_rate | CONTRACT-2 G2 |
| F-COMMON-003 | 헤더에서 회원 등급을 고르고 적용한다(예약 화면의 같은 헤더 포함) | 공용: templates/partials/header_extra.html | T-COMMON-003-FUNC-001 → test_s1_tier_select_applies_gold_and_back | CONTRACT-2 S1 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new | T-PICKUP-001-FUNC-001 → test_ok_accepted_saves_reservation_and_notification · test_ok_rejected_saves_nothing | CONTRACT-3 OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new | T-PICKUP-002-FUNC-001 → test_rp2_opening_hours_boundaries | CONTRACT-3 RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_two_hours_after_now | CONTRACT-3 RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_seven_days_boundaries | CONTRACT-3 RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_boundaries | CONTRACT-3 RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new | T-PICKUP-006-FUNC-001 → test_rp6_same_time_capacity_boundaries · test_rp6_default_limit_when_no_capacity_row · test_rp6_other_product_not_counted | CONTRACT-3 RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어겨도 안내는 우선순위가 가장 높은 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only | CONTRACT-3 PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new | T-PICKUP-008-REG-001 → test_c1_closed_monday_rejected · test_c1_open_sunday_accepted · test_c1_other_closed_weekday | CONTRACT-3 C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new | T-PICKUP-009-REG-001 → test_c2_other_time_over_limit_rejected · test_c2_other_time_exact_limit_accepted · test_c2_sum_of_several_times_and_other_day_not_counted · test_c2_other_day_alone_not_counted · test_c2_seoul_morning_counts_on_same_day | CONTRACT-3 C2 |
| F-PICKUP-010 | 「예약 현황」 표에 날짜 · 매장 · 상품별 합계와 한도 초과가 보인다 | reservations/status.py:daily_status, templates/reservations/_status.html | T-PICKUP-010-FUNC-001 → test_st_total_at_limit_is_normal · test_st_over_limit_and_seoul_date · test_st_empty_message | CONTRACT-3 ST |
| F-COMMON-001 | 헤더 메뉴에 장바구니와 「픽업 예약」 링크가 보인다 | 공용: templates/partials/nav_extra.html | | CONTRACT-3 새 기능 |
| F-COMMON-002 | 픽업 예약 화면이 열린다 | reservations/views.py:reservation_new, reservations/urls.py, templates/reservations/new.html | T-COMMON-002-FUNC-001 → test_open_screen_with_form | CONTRACT-3 OPEN |
