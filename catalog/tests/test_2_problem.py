"""문제 2 재현 테스트: 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다(harness/CONTRACT-2.md 「재현 테스트」)."""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class MemberPriceProblemTest(TestCase):
    def setUp(self):
        bread = make_category("식빵", "bread", display_order=1)
        make_product("호두 깜빠뉴", bread, price=4350, slug="walnut-campagne")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_equals_detail_price(self):
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        self.assertEqual(seen["cart_unit"], seen["detail"], f"장바구니 단가 {seen['cart_unit']} · 상세 회원가 {seen['detail']} (같아야 한다)")
        self.assertEqual(seen["cart_unit"], "3,910원", f"장바구니 단가 {seen['cart_unit']} (정답 3,910원)")

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_total_equals_order_total(self):
        seen = screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold")
        self.assertEqual(seen["cart_total"], seen["order_total"], f"장바구니 합계 {seen['cart_total']} · 주문 금액 {seen['order_total']} (같아야 한다)")
        self.assertEqual(seen["cart_total"], "7,820원", f"장바구니 합계 {seen['cart_total']} (정답 7,820원 = 3,910원 × 2)")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_screens_follow_setting_15(self):
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            report = follow_report(screen_prices(self.client, "walnut-campagne", quantity=2, tier="gold"))
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), describe_follow(report))

    # 기능: 할인율은 설정 한 곳에서만 읽고 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_setting_read_once_no_hardcoded_rate(self):
        found = source_report()
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {len(found['setting_reads'])}곳 (정답 1곳): {found['setting_reads']}")
        self.assertEqual(len(found["literals"]), 0, f"하드코딩 {len(found['literals'])}곳 (정답 0곳): {found['literals']}")
