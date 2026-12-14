"""문제 2 회귀 테스트: 고치기 전후 모두 통과해야 하는 기능(harness/CONTRACT-2.md 「지킬 기능」).

맞다고 볼 값은 업무 규칙(docs/rules-2.md P1~P4)으로 계산한 값이다. 화면에 보이는 금액 · 문구로만 확인한다.
장바구니 단가가 규칙과 다른 알려진 버그(정가 4,350원 골드)는 재현 테스트(test_2_problem.py C1)가 맡는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _text, screen_prices, set_tier


def add_to_cart_and_order(client, items, tier="gold"):
    """(상품, 수량) 여러 개를 담아 주문하고 주문 완료 화면의 합계 글자를 돌려준다."""
    set_tier(client, tier)
    client.post("/cart/clear/")
    for product, quantity in items:
        client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
    page = client.post("/order/", follow=True).content.decode("utf-8")
    return _text(page, "order-total")


class PricingFeatureTest(TestCase):
    def setUp(self):
        self.bread = make_category("식빵", "bread", display_order=1)
        # 정가 4,350원: 4,350 × 90 ÷ 100 = 3,915 → 버릴 끝자리가 있다 → 3,910원
        self.walnut = make_product("호두 깜빠뉴", self.bread, price=4350, slug="walnut-campagne")
        # 정가 5,000원: 5,000 × 90 ÷ 100 = 4,500 → 버릴 끝자리가 없다 → 4,500원
        self.plain = make_product("우유 식빵", self.bread, price=5000, slug="milk-bread")
        # 정가 2,995원: 일반 등급 3개 → 줄 금액 8,985원
        self.odd = make_product("단팥빵", self.bread, price=2995, slug="red-bean")
        # 정가 2,990원: 2,990 × 90 ÷ 100 = 2,691 → 2,690원
        self.tail = make_product("소금빵", self.bread, price=2990, slug="salt-bread")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보이고, 헤더 배너가 없다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price_everywhere(self):
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="basic")
        for screen, expected in [
            ("list", "4,350원"), ("detail", "4,350원"), ("cart_unit", "4,350원"), ("cart_line", "8,700원"),
            ("cart_total", "8,700원"), ("order_unit", "4,350원"), ("order_total", "8,700원"),
        ]:
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], expected, f"일반 등급 {screen}: {seen[screen]} (정답 {expected}, 정가 4,350원)")
        self.assertEqual(seen["banner"], "", f"일반 등급 배너: 「{seen['banner']}」 (정답: 배너 없음)")

    # 기능: 일반 등급에는 모든 화면에서 정가가 보이고, 헤더 배너가 없다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_three_items_line_and_no_banner(self):
        seen = screen_prices(self.client, "red-bean", quantity=3, tier="basic")
        for screen, expected in [
            ("cart_unit", "2,995원"), ("cart_line", "8,985원"), ("cart_total", "8,985원"),
            ("order_unit", "2,995원"), ("order_total", "8,985원"),
        ]:
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], expected, f"일반 등급 {screen}: {seen[screen]} (정답 {expected}, 2,995원 × 3개)")
        self.assertEqual(seen["banner"], "")
        for url in ["/", "/products/", "/cart/", "/reservations/new/"]:
            with self.subTest(url=url):
                self.assertNotContains(self.client.get(url), 'id="member-banner"')

    # 기능: 일반 등급에는 모든 화면에서 정가가 보이고, 헤더 배너가 없다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_gold_same_product_is_discounted_on_list_and_detail(self):
        seen = screen_prices(self.client, "walnut-campagne", quantity=1, tier="gold")
        self.assertEqual(seen["list"], "3,910원", f"골드 목록: {seen['list']} (정답 3,910원)")
        self.assertEqual(seen["detail"], "3,910원", f"골드 상세: {seen['detail']} (정답 3,910원)")

    # 기능: 골드 회원가는 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_floor_with_tail_4350(self):
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        for screen in ["list", "detail", "order_unit"]:
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], "3,910원", f"골드 {screen}: {seen[screen]} (정답 3,910원 = 4,350원 × 90 ÷ 100 = 3,915원에서 10원 미만 버림)")

    # 기능: 골드 회원가는 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_no_tail_5000(self):
        seen = screen_prices(self.client, "milk-bread", quantity=2, tier="gold")
        for screen in ["list", "detail", "cart_unit", "order_unit"]:
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], "4,500원", f"골드 {screen}: {seen[screen]} (정답 4,500원 = 5,000원 × 90 ÷ 100)")

    # 기능: 골드 회원가는 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_floor_not_round_2990(self):
        seen = screen_prices(self.client, "salt-bread", quantity=1, tier="gold")
        for screen in ["list", "detail", "cart_unit", "order_unit"]:
            with self.subTest(screen=screen):
                self.assertEqual(seen[screen], "2,690원", f"골드 {screen}: {seen[screen]} (정답 2,690원 = 2,990원 × 90 ÷ 100 = 2,691원에서 10원 미만 버림)")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_order_line_is_unit_times_quantity(self):
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        self.assertEqual(seen["order_unit"], "3,910원", f"주문 단가: {seen['order_unit']} (정답 3,910원)")
        self.assertEqual(seen["order_total"], "7,820원", f"주문 금액: {seen['order_total']} (정답 7,820원 = 3,910원 × 2)")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_cart_line_and_total_gold_5000(self):
        seen = screen_prices(self.client, "milk-bread", quantity=2, tier="gold")
        self.assertEqual(seen["cart_line"], "9,000원", f"장바구니 줄 금액: {seen['cart_line']} (정답 9,000원 = 4,500원 × 2)")
        self.assertEqual(seen["cart_total"], "9,000원", f"장바구니 합계: {seen['cart_total']} (정답 9,000원)")
        self.assertEqual(seen["order_total"], "9,000원", f"주문 금액: {seen['order_total']} (정답 9,000원)")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_order_total_sums_lines(self):
        total = add_to_cart_and_order(self.client, [(self.walnut, 2), (self.plain, 1)])
        self.assertEqual(total, "12,320원", f"주문 금액: {total} (정답 12,320원 = 3,910원 × 2 + 4,500원 × 1)")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_matches_rate_gold_10(self):
        seen = screen_prices(self.client, "walnut-campagne", quantity=1, tier="gold")
        self.assertEqual(seen["banner"], "골드 회원 10% 할인", f"상세 배너: 「{seen['banner']}」 (정답 「골드 회원 10% 할인」)")

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_on_every_screen(self):
        set_tier(self.client, "gold")
        for url in ["/", "/products/", "/products/walnut-campagne/", "/cart/", "/reservations/new/"]:
            with self.subTest(url=url):
                text = _text(self.client.get(url).content.decode("utf-8"), "member-banner")
                self.assertEqual(text, "골드 회원 10% 할인", f"{url} 배너: 「{text}」 (정답 「골드 회원 10% 할인」)")

    # 기능: 헤더에서 회원 등급을 고르고 적용하면 그 등급으로 바뀐다(예약 화면의 같은 헤더 포함) (새 기능) · F-COMMON-003 · T-COMMON-003-FUNC-001
    def test_s1_tier_select_applies_gold_and_back(self):
        for url in ["/", "/reservations/new/"]:
            with self.subTest(url=url):
                self.client.post("/member/tier/", {"tier": "basic", "next": url})
                page = self.client.get(url).content.decode("utf-8")
                self.assertIn('id="tier-apply"', page, f"{url}: 등급 적용 버튼이 없다")
                self.assertNotIn('value="gold" selected', page)
                response = self.client.post("/member/tier/", {"tier": "gold", "next": url})
                self.assertRedirects(response, url, fetch_redirect_response=False)
                page = self.client.get(url).content.decode("utf-8")
                self.assertIn('value="gold" selected', page, f"{url}: 골드 적용 뒤 헤더에 골드 등급이 선택돼 보이지 않는다")
                self.assertIn('id="member-banner"', page)
                self.client.post("/member/tier/", {"tier": "basic", "next": url})
                page = self.client.get(url).content.decode("utf-8")
                self.assertIn('value="basic" selected', page, f"{url}: 일반으로 되돌린 뒤 헤더에 일반 등급이 선택돼 보이지 않는다")
