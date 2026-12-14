"""문제 1 회귀 테스트: 고치기 전후 모두 통과해야 하는 기능(harness/CONTRACT-1.md 「지킬 기능」).

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 화면에 보이는 글자(상품 목록 표)로만 확인한다.
"""

from django.test import TestCase

from catalog.models import Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows


def list_rows(client, url="/products/"):
    response = client.get(url)
    assert response.status_code == 200, f"{url} → 응답 {response.status_code}"
    return read_rows(response.content)


class ProductListFeatureTest(TestCase):
    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)
        self.bread = make_category("식빵", "bread", display_order=2)
        self.open_store = make_store("본점")

    # 기능: 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products(self):
        make_product("판매 A", self.cake)
        make_product("판매 B", self.cake)
        make_product("판매 C", self.bread)
        make_product("판매 중지 상품", self.cake, is_active=False)
        rows = list_rows(self.client)
        self.assertEqual(len(rows), 3, f"판매 중 3개 + 판매 중지 1개 → {len(rows)}줄(정답 3줄)")
        self.assertNotIn("판매 중지 상품", names(rows))

    # 기능: 판매 중인 상품만 목록에 보인다
    def test_r1_no_active_products_message(self):
        make_product("판매 중지 상품", self.cake, is_active=False)
        response = self.client.get("/products/")
        self.assertEqual(read_rows(response.content), [])
        self.assertContains(response, "판매 중인 상품이 없습니다.")

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_order_category_then_name(self):
        make_product("호두 롤", self.cake)
        make_product("녹차 롤", self.cake)
        make_product("우유 식빵", self.bread)
        self.assertEqual(names(list_rows(self.client)), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_beats_name_order(self):
        make_product("가래떡 식빵", self.bread)
        make_product("호두 롤", self.cake)
        self.assertEqual(names(list_rows(self.client)), ["호두 롤", "가래떡 식빵"])

    def _ingredients_of(self, ingredients):
        make_product("재료 시험", self.cake, ingredients=ingredients)
        return by_name(list_rows(self.client))["재료 시험"]["ingredients"]

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_not_shortened(self):
        self.assertEqual(self._ingredients_of(["호두", "버터", "밀가루"]), "밀가루, 버터, 호두")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_shortened(self):
        self.assertEqual(self._ingredients_of(["호두", "버터", "밀가루", "설탕"]), "밀가루, 버터, 설탕 외 1개")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_five_ingredients_shortened(self):
        self.assertEqual(self._ingredients_of(["호두", "버터", "밀가루", "설탕", "달걀"]), "달걀, 밀가루, 버터 외 2개")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_no_ingredients_blank(self):
        self.assertEqual(self._ingredients_of([]), "")

    def _stock_of(self, stocks):
        make_product("재고 시험", self.cake, stocks=stocks)
        return by_name(list_rows(self.client))["재고 시험"]["stock"]

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sum_open_stores_only(self):
        gangnam = make_store("강남점")
        suwon = make_store("수원점", is_open=False)
        self.assertEqual(self._stock_of([(self.open_store, 3), (gangnam, 4), (suwon, 10)]), "7개")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_only_closed_store_is_soldout(self):
        suwon = make_store("수원점", is_open=False)
        self.assertEqual(self._stock_of([(self.open_store, 0), (suwon, 5)]), "품절")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_one_in_stock(self):
        self.assertEqual(self._stock_of([(self.open_store, 1)]), "1개")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_no_stock_rows_is_soldout(self):
        self.assertEqual(self._stock_of([]), "품절")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_not_inflated_by_reviews(self):
        gangnam = make_store("강남점")
        make_product(
            "재고 리뷰 시험", self.cake, stocks=[(self.open_store, 3), (gangnam, 4)], reviews=[4, 5, 5, (1, True)]
        )
        row = by_name(list_rows(self.client))["재고 리뷰 시험"]
        self.assertEqual(row["stock"], "7개", "재고 3 + 4, 리뷰 4개가 있어도 재고 합은 7개(정답 7개)")
        self.assertEqual(row["rating"], "4.7 (3)", "보이는 리뷰 4·5·5 → 평균 4.67 → 4.7, 재고 2행이 있어도 리뷰 3개")

    def _rating_of(self, reviews):
        product = make_product("별점 시험", self.cake, reviews=reviews)
        return by_name(list_rows(self.client))["별점 시험"]["rating"], product

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_hidden_excluded_and_half_up(self):
        rating, _ = self._rating_of([4, 4, 5, 4, (1, True)])
        self.assertEqual(rating, "4.3 (4)", "보이는 리뷰 4,4,5,4 + 숨김 1 → 평균 4.25 → 4.3(5 이상 올림)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_rounds_down(self):
        rating, _ = self._rating_of([4, 4, 5])
        self.assertEqual(rating, "4.3 (3)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review(self):
        rating, _ = self._rating_of([5])
        self.assertEqual(rating, "5.0 (1)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_only_hidden_is_no_review(self):
        rating, _ = self._rating_of([(3, True)])
        self.assertEqual(rating, "리뷰 없음")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_reviews(self):
        rating, _ = self._rating_of([])
        self.assertEqual(rating, "리뷰 없음")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_detail_shows_same_rating(self):
        rating, product = self._rating_of([4, 4, 5, 4, (1, True)])
        response = self.client.get(f"/products/{product.slug}/")
        self.assertContains(response, rating)

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        make_product("링크 시험", self.cake, slug="cake-001")
        row = by_name(list_rows(self.client))["링크 시험"]
        self.assertEqual(row["href"], "/products/cake-001/")
        self.assertEqual(self.client.get(row["href"]).status_code, 200)

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_visible_next_request(self):
        gangnam = make_store("강남점")
        product = make_product("변경 시험", self.cake, stocks=[(self.open_store, 3), (gangnam, 4)])
        self.assertEqual(by_name(list_rows(self.client))["변경 시험"]["stock"], "7개")
        Stock.objects.filter(product=product, store=self.open_store).update(quantity=8)
        self.assertEqual(by_name(list_rows(self.client))["변경 시험"]["stock"], "12개")

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_visible_next_request(self):
        product = make_product("변경 시험", self.cake, reviews=[4])
        self.assertEqual(by_name(list_rows(self.client))["변경 시험"]["rating"], "4.0 (1)")
        product.reviews.create(rating=5)
        self.assertEqual(by_name(list_rows(self.client))["변경 시험"]["rating"], "4.5 (2)")

    # 기능: 종류를 고르면 그 종류의 상품만 보인다
    def test_r8_category_filter(self):
        make_product("케이크 A", self.cake)
        make_product("케이크 B", self.cake)
        make_product("식빵 A", self.bread)
        self.assertEqual(names(list_rows(self.client, "/products/?category=cake")), ["케이크 A", "케이크 B"])
        self.assertEqual(len(list_rows(self.client)), 3, "종류를 고르지 않으면 3줄(정답 3줄)")

    # 기능: 종류를 고르면 그 종류의 상품만 보인다
    def test_r8_category_filter_excludes_inactive(self):
        make_product("케이크 A", self.cake)
        make_product("케이크 B", self.cake)
        make_product("케이크 중지", self.cake, is_active=False)
        self.assertEqual(names(list_rows(self.client, "/products/?category=cake")), ["케이크 A", "케이크 B"])

    # 기능: 판매 중인 상품이 한 화면에 모두 보인다
    def test_c1_all_products_on_one_page(self):
        for i in range(25):
            make_product(f"상품 {i:02d}", self.cake)
        rows = list_rows(self.client)
        self.assertEqual(len(rows), 25, f"판매 중 상품 25개 → {len(rows)}줄(정답 25줄)")
