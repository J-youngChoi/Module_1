"""문제 3 재현 테스트: 고치기 전에는 실패가 정상, 고친 뒤 통과(harness/CONTRACT-3.md 「재현 테스트」).

맞다고 볼 값은 업무 규칙(docs/rules-3.md RP1 · RP6)으로 계산한 값이다. 지금 화면의 결과를 베끼지 않는다.
지금 = 2026-12-01(화) 14:00 서울 시각. 7일 안의 월요일은 12-07, 일요일은 12-06이다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
DONE = "예약 완료: 확인 번호 P"


def over(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


class PickupProblemBase(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.category = make_category("빵", "bread")
        self.product = make_product("호두 깜빠뉴", self.category, slug=SLUG)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)

    def prior(self, when, quantity):
        Reservation.objects.create(store=self.store, product=self.product, quantity=quantity,
                                   pickup_at=at(when), created_at=at(NOW))

    def book(self, store, quantity, date, time):
        with frozen_now(NOW):
            return reserve(self.client, store, SLUG, quantity, date, time)["message"]

    def check_rejected(self, expected, quantity, date, time, label, store=None):
        before = saved_counts()
        shown = self.book(store or self.store, quantity, date, time)
        self.assertEqual(shown, expected, f"{label}: 화면 「{shown}」 (정답 「{expected}」)")
        self.assertEqual(saved_counts(), before, f"{label}: 거절인데 저장된 데이터가 늘었다(예약 · 알림)")

    def check_accepted(self, quantity, date, time, label, store=None):
        shown = self.book(store or self.store, quantity, date, time)
        self.assertTrue(shown.startswith(DONE), f"{label}: 화면 「{shown}」 (정답: 「예약 완료: 확인 번호 P…」)")


class ClosedWeekdayProblemTest(PickupProblemBase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_monday_rejected(self):
        self.check_rejected("선택한 날(월요일)은 본점 휴무일입니다.", 2, "2026-12-07", "11:00", "휴무 요일인 월요일 12-07 11:00")

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_open_sunday_accepted(self):
        self.check_accepted(2, "2026-12-06", "11:00", "휴무가 아닌 일요일 12-06 11:00")

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_other_closed_weekday(self):
        branch = make_pickup_store("분점", opens=8, closes=20, closed_weekday=6)  # 일요일 휴무
        self.check_rejected("선택한 날(일요일)은 분점 휴무일입니다.", 2, "2026-12-06", "11:00", "일요일 휴무 매장의 일요일", store=branch)
        self.check_accepted(2, "2026-12-07", "11:00", "일요일 휴무 매장의 월요일", store=branch)


class DailyTotalProblemTest(PickupProblemBase):
    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_other_time_over_limit_rejected(self):
        self.prior("2026-12-02 11:00", 10)
        self.check_rejected(over(2), 3, "2026-12-02", "12:00", "11:00에 10개가 있을 때 12:00에 3개")

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_other_time_exact_limit_accepted(self):
        self.prior("2026-12-02 11:00", 10)
        self.check_accepted(2, "2026-12-02", "12:00", "11:00에 10개가 있을 때 12:00에 2개")

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_sum_of_several_times_and_other_day_not_counted(self):
        self.prior("2026-12-02 11:00", 5)
        self.prior("2026-12-02 14:00", 5)
        self.prior("2026-12-03 11:00", 10)  # 다른 날은 더하지 않는다
        self.check_rejected(over(2), 3, "2026-12-02", "12:00", "11:00 5개 + 14:00 5개가 있을 때 12:00에 3개")
        self.check_accepted(2, "2026-12-02", "12:00", "같은 조건에서 2개")

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_other_day_alone_not_counted(self):
        self.prior("2026-12-03 11:00", 10)
        self.check_accepted(10, "2026-12-02", "12:00", "다른 날 10개만 있을 때 12-02 12:00에 10개")

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_seoul_morning_counts_on_same_day(self):
        self.prior("2026-12-02 08:00", 10)  # 서울 08:00은 UTC로 전날이지만 서울 날짜 12-02다
        self.check_rejected(over(2), 3, "2026-12-02", "12:00", "08:00에 10개가 있을 때 12:00에 3개")
