"""BR1: landed cost for Japan stores. Pure calculations, no database."""

from decimal import Decimal as D

from pricing.services import LandedCost, landed_cost


def test_every_line_is_itemized_and_import_fee_is_on_the_figure_price_only():
    # ¥10,000 at $0.0065, ¥300 flat + 5% proxy, ¥2,000 shipping, 12.5% import rate.
    result = landed_cost(
        D(10000),
        D("0.0065"),
        flat_fee_yen=D(300),
        proxy_percent=D(5),
        shipping_yen=D(2000),
        import_percent=D("12.5"),
    )

    assert result == LandedCost(
        figure_usd=D("65.00"),  # 10,000 × 0.0065
        proxy_fee=D("5.20"),  # 300 × 0.0065 + 65.00 × 5%
        shipping=D("13.00"),  # 2,000 × 0.0065
        import_fee=D("8.13"),  # 65.00 × 12.5% (not 10.40, which would tax fees and shipping too)
        total=D("91.33"),
    )


def cost(yen, *, flat=0, percent=0, shipping=6000, import_percent="12.5", rate="0.0062093"):
    return landed_cost(
        D(yen),
        D(rate),
        flat_fee_yen=D(flat),
        proxy_percent=D(percent),
        shipping_yen=D(shipping),
        import_percent=D(import_percent),
    )


def test_research_appendix_b_worked_example():
    # docs/research.md Appendix B: Frieren 1/7 at ¥19,800, ECB rate on 2026-12-04, direct store,
    # EMS ¥5,990, 12.5% import rate → about $175.50 (vs. Sideshow's $180).
    result = cost(19800, shipping=5990)

    assert result.figure_usd == D("122.94")
    assert result.proxy_fee == D("0.00")
    assert result.shipping == D("37.19")
    assert result.import_fee == D("15.37")
    assert result.total == D("175.50")


def test_doorzo_flat_fee_only():
    result = cost(19800, flat=300)  # Doorzo: ¥300 flat, 0%
    assert result.proxy_fee == D("1.86")  # 300 × 0.0062093 = 1.86279
    assert result.total == D("122.94") + D("1.86") + D("37.26") + D("15.37")


def test_amiami_has_no_proxy_fee():
    result = cost(19800, flat=0, percent=0)
    assert result.proxy_fee == D(0)
    assert result.total == result.figure_usd + result.shipping + result.import_fee


def test_percent_fee_only():
    result = cost(10000, percent="12.5", rate="0.0065", shipping=0, import_percent=0)
    assert result.proxy_fee == D("8.13")  # 65.00 × 12.5% = 8.125
    assert result.total == D("73.13")


def test_shipping_is_whatever_yen_amount_is_passed_in():
    # The caller passes the store default or the collector's override; only shipping changes.
    default, override = cost(19800, shipping=6000), cost(19800, shipping=2500)
    assert default.shipping == D("37.26")
    assert override.shipping == D("15.52")
    assert default.import_fee == override.import_fee
    assert default.total - override.total == D("21.74")


def test_zero_import_rate_adds_no_import_fee():
    assert cost(19800, import_percent=0).import_fee == D(0)


def test_every_line_is_a_decimal():
    result = cost(19800, flat=300, percent=5)
    for value in vars(result).values():
        assert isinstance(value, D)
