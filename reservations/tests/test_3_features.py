"""문제 3 회귀 테스트: 고치기 전후 모두 통과해야 하는 기능(harness/CONTRACT-3.md 「지킬 기능」).

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 화면의 결과 문구와 저장된 데이터 수로만 확인한다.
공통 조건: 본점 08:00~20:00 월요일 휴무, 상품 호두 깜빠뉴(본점 하루 한도 12개), 지금 = 2026-12-01(화) 14:00 서울 시각.
픽업 날짜는 화~토요일로 잡는다(월 · 일요일은 휴무 요일 판단을 고치는 재현 테스트 C1의 몫이다).
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
DONE = "예약 완료: 확인 번호 P"
MSG_QTY = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."


def over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupBase(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.category = make_category("빵", "bread")
        self.product = make_product("호두 깜빠뉴", self.category, slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def fresh(self):
        Reservation.objects.all().delete()  # 알림도 함께 지워진다

    def prior(self, when, quantity, product=None):
        Reservation.objects.create(store=self.store, product=product or self.product, quantity=quantity,
                                   pickup_at=at(when), created_at=at(NOW))

    def book(self, quantity, date, time):
        with frozen_now(NOW):
            return reserve(self.client, self.store, SLUG, quantity, date, time)["message"]

    def assert_rejected(self, expected, quantity, date, time, label):
        before = saved_counts()
        shown = self.book(quantity, date, time)
        self.assertEqual(shown, expected, f"{label}: 화면 「{shown}」 (정답 「{expected}」)")
        self.assertEqual(saved_counts(), before, f"{label}: 거절인데 저장된 데이터가 늘었다(예약 · 알림)")

    def assert_accepted(self, quantity, date, time, label):
        shown = self.book(quantity, date, time)
        self.assertTrue(shown.startswith(DONE), f"{label}: 화면 「{shown}」 (정답: 「예약 완료: 확인 번호 P…」)")


class PickupFeatureTest(PickupBase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_accepted_saves_reservation_and_notification(self):
        shown = self.book(2, "2026-12-02", "11:00")
        self.assertTrue(shown.startswith(DONE), f"수요일 11:00 2개: 화면 「{shown}」 (정답: 「예약 완료: 확인 번호 P…」)")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_rejected_saves_nothing(self):
        self.assert_rejected(MSG_QTY, 11, "2026-12-02", "11:00", "수량 11개")
        self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_opening_hours_boundaries(self):
        rows = [("19:30", None), ("19:31", MSG_HOURS), ("08:00", None), ("07:59", MSG_HOURS)]
        for time, expected in rows:
            with self.subTest(time=time):
                self.fresh()
                if expected is None:
                    self.assert_accepted(2, "2026-12-02", time, f"수요일 {time}")
                else:
                    self.assert_rejected(expected, 2, "2026-12-02", time, f"수요일 {time}")

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_two_hours_after_now(self):
        rows = [("16:00", None), ("15:59", MSG_LEAD), ("16:01", None), ("15:00", MSG_LEAD)]
        for time, expected in rows:
            with self.subTest(time=time):
                self.fresh()
                if expected is None:
                    self.assert_accepted(2, "2026-12-01", time, f"지금 14:00일 때 오늘 {time}")
                else:
                    self.assert_rejected(expected, 2, "2026-12-01", time, f"지금 14:00일 때 오늘 {time}")

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_seven_days_boundaries(self):
        rows = [("2026-12-08", None), ("2026-12-09", MSG_DAYS), ("2026-12-02", None)]
        for date, expected in rows:
            with self.subTest(date=date):
                self.fresh()
                if expected is None:
                    self.assert_accepted(2, date, "11:00", f"{date} 11:00")
                else:
                    self.assert_rejected(expected, 2, date, "11:00", f"{date} 11:00")

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_boundaries(self):
        rows = [(1, None), (10, None), (0, MSG_QTY), (11, MSG_QTY)]
        for quantity, expected in rows:
            with self.subTest(quantity=quantity):
                self.fresh()
                if expected is None:
                    self.assert_accepted(quantity, "2026-12-02", "11:00", f"{quantity}개")
                else:
                    self.assert_rejected(expected, quantity, "2026-12-02", "11:00", f"{quantity}개")

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_capacity_boundaries(self):
        rows = [(2, None), (3, over(2))]  # 한도 12개, 같은 시각에 10개가 있을 때
        for quantity, expected in rows:
            with self.subTest(quantity=quantity):
                self.fresh()
                self.prior("2026-12-02 11:00", 10)
                if expected is None:
                    self.assert_accepted(quantity, "2026-12-02", "11:00", f"11:00에 10개가 있을 때 {quantity}개")
                else:
                    self.assert_rejected(expected, quantity, "2026-12-02", "11:00", f"11:00에 10개가 있을 때 {quantity}개")

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_default_limit_when_no_capacity_row(self):
        DailyCapacity.objects.all().delete()  # 한도 행이 없으면 하루 한도 20개
        rows = [(5, None), (6, over(5))]  # 같은 시각에 15개가 있을 때
        for quantity, expected in rows:
            with self.subTest(quantity=quantity):
                self.fresh()
                self.prior("2026-12-02 11:00", 15)
                if expected is None:
                    self.assert_accepted(quantity, "2026-12-02", "11:00", f"한도 20개, 15개가 있을 때 {quantity}개")
                else:
                    self.assert_rejected(expected, quantity, "2026-12-02", "11:00", f"한도 20개, 15개가 있을 때 {quantity}개")

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_other_product_not_counted(self):
        other_product = make_product("우유 식빵", self.category, slug="milk-bread")
        self.prior("2026-12-02 11:00", 10, product=other_product)  # 다른 상품의 예약은 더하지 않는다
        self.assert_accepted(3, "2026-12-02", "11:00", "다른 상품 예약 10개가 있을 때 3개")

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_message_only(self):
        # (이름, 먼저 있던 예약, 픽업 날짜, 시각, 수량, 정답 안내)
        rows = [
            ("수량 11개 + 8일째 + 07:59", [], "2026-12-09", "07:59", 11, MSG_QTY),
            ("8일째 + 07:59 (수량은 정상)", [], "2026-12-09", "07:59", 2, MSG_DAYS),
            ("영업시간 밖 + 2시간 안 (오늘 07:00)", [], "2026-12-01", "07:00", 2, MSG_HOURS),
            ("영업시간 밖 + 한도 초과 (19:45에 10개가 있을 때 3개)", [("2026-12-02 19:45", 10)], "2026-12-02", "19:45", 3, MSG_HOURS),
            ("2시간 안 + 한도 초과 (오늘 15:00에 10개가 있을 때 3개)", [("2026-12-01 15:00", 10)], "2026-12-01", "15:00", 3, MSG_LEAD),
        ]
        for name, priors, date, time, quantity, expected in rows:
            with self.subTest(case=name):
                self.fresh()
                for when, count in priors:
                    self.prior(when, count)
                self.assert_rejected(expected, quantity, date, time, name)

    # 기능: 「예약 현황」 표에 날짜 · 매장 · 상품별 합계와 한도 초과가 보인다 (ST) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_st_total_at_limit_is_normal(self):
        self.prior("2026-12-02 11:00", 10)
        self.assert_accepted(2, "2026-12-02", "11:00", "10개가 있을 때 2개")
        rows = self.status_rows()
        self.assertEqual(len(rows), 1, f"예약 현황 {len(rows)}줄 (정답 1줄: 12-02 본점 호두 깜빠뉴)")
        row = rows[0]
        self.assertEqual(row["date"], "12-02(수)")
        self.assertTrue(row["store"].startswith("본점"), f"매장 칸 「{row['store']}」")
        self.assertEqual(row["product"], "호두 깜빠뉴")
        self.assertEqual((row["total"], row["limit"]), ("12개", "12개"))
        self.assertEqual(row["state"], "정상", "합계 12개 = 한도 12개는 「한도 초과」가 아니다")

    # 기능: 「예약 현황」 표에 날짜 · 매장 · 상품별 합계와 한도 초과가 보인다 (ST) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_st_over_limit_and_seoul_date(self):
        self.prior("2026-12-02 11:00", 10)
        self.prior("2026-12-02 08:00", 3)  # 서울 08:00은 UTC로 전날 — 서울 날짜 12-02에 더해야 한다
        rows = self.status_rows()
        self.assertEqual(len(rows), 1, f"예약 현황 {len(rows)}줄 (정답 1줄)")
        self.assertEqual(rows[0]["date"], "12-02(수)")
        self.assertEqual((rows[0]["total"], rows[0]["limit"]), ("13개", "12개"))
        self.assertEqual(rows[0]["state"], "한도 초과")

    # 기능: 「예약 현황」 표에 날짜 · 매장 · 상품별 합계와 한도 초과가 보인다 (ST) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_st_empty_message(self):
        html = self.client.get("/reservations/new/").content.decode("utf-8")
        self.assertIn("아직 예약이 없습니다.", html)

    # 기능: 픽업 예약 화면이 열린다 (OPEN) · F-COMMON-002 · T-COMMON-002-FUNC-001
    def test_open_screen_with_form(self):
        response = self.client.get("/reservations/new/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn('id="reservation-form"', html)
        self.assertIn('name="store"', html)
        self.assertIn('name="product"', html)
        self.assertIn("본점", html)
        self.assertIn("호두 깜빠뉴", html)

    def status_rows(self):
        html = self.client.get("/reservations/new/").content.decode("utf-8")
        rows = []
        for tr in re.findall(r"<tr>(.*?)</tr>", html, flags=re.S):
            cells = dict(re.findall(r'data-col="(\w+)"[^>]*>(.*?)</td>', tr, flags=re.S))
            if cells:
                rows.append({k: re.sub(r"<[^>]+>", "", v).strip() for k, v in cells.items()})
        return rows
