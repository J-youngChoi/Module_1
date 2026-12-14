"""상품 목록 표의 회원가 칸에 쓰는 템플릿 필터.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
"""

from django import template
from django.conf import settings

register = template.Library()


def discount_rate(tier):
    """회원 등급의 할인율(%). 할인율은 설정 MEMBER_DISCOUNT_RATES에서만 읽는다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


def unit_price(price, tier):
    """정가와 회원 등급으로 화면 · 장바구니 · 주문이 함께 쓰는 단가(원)를 계산한다.

    할인이 없는 등급은 정가 그대로, 할인이 있으면 할인율만큼 깎고 10원 미만을 버린다.
    """
    rate = discount_rate(tier)
    if rate == 0:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10  # 10원 미만 버림


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 목록에 보일 회원가(원)를 계산한다."""
    return unit_price(price, tier)
