"""문제 1 재현 테스트: 고치기 전에는 실패가 정상, 고친 뒤 통과한다(harness/CONTRACT-1.md 「재현 테스트」)."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store


def count_queries(client, url="/products/"):
    with CaptureQueriesContext(connection) as captured:
        response = client.get(url)
    assert response.status_code == 200, f"{url} → 응답 {response.status_code}"
    return len(captured)


class ProductListQueryCountTest(TestCase):
    # 문제: 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_product_count(self):
        category = make_category("대량", "bulk", display_order=1)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category=category, stores=stores)
        few = count_queries(self.client)
        make_products(20, category=category, stores=stores)
        many = count_queries(self.client)
        if many != few:
            self.fail(f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가). 증가가 0이어야 한다")
        if many > 8:
            self.fail(f"상품 25개 → 쿼리 {many}개. 8개 이하여야 한다")
