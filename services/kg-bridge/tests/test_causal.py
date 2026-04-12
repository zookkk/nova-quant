"""
因果验证模块测试
"""
import pytest


def test_causal_verifier_basic():
    """测试因果验证器基本功能"""
    from src.causal_verifier import get_causal_verifier

    verifier = get_causal_verifier()
    result = verifier.verify(
        symbol="601398.SH",
        treatment="event_sentiment",
        outcome="stock_return_5d",
        common_causes=["market_return", "industry_return"],
    )

    assert result["success"] is True
    assert "causal_effect" in result
    assert "confidence" in result
    assert 0 <= result["confidence"] <= 1


def test_causal_verifier_event_to_price():
    """测试事件到股价的因果验证"""
    from src.causal_verifier import get_causal_verifier

    verifier = get_causal_verifier()
    result = verifier.verify_event_to_price(
        symbol="601398.SH",
        window_days=5,
    )

    assert result["success"] is True
    assert "causal_effect" in result


def test_causal_verifier_batch():
    """测试批量因果验证"""
    from src.causal_verifier import get_causal_verifier

    verifier = get_causal_verifier()
    result = verifier.batch_verify(
        symbols=["601398.SH", "601939.SH"],
        verification_type="event_to_price",
    )

    assert "results" in result
    assert len(result["results"]) == 2


def test_confounding_controller_identify():
    """测试混淆因素识别"""
    from src.confounding_control import get_confounding_controller

    controller = get_confounding_controller()
    result = controller.identify_confounders(
        symbol="601398.SH",
        treatment="event_sentiment",
        outcome="stock_return_5d",
    )

    assert "confounders" in result
    assert "control_variables" in result
    assert len(result["control_variables"]) > 0


def test_confounding_controller_report():
    """测试混淆因素报告"""
    from src.confounding_control import get_confounding_controller

    controller = get_confounding_controller()
    result = controller.get_confounder_report(
        symbol="601398.SH",
        treatment="event_sentiment",
        outcome="stock_return_5d",
    )

    assert "identified_confounders" in result
    assert "control_variables" in result


def test_confounding_controller_propensity_score():
    """测试倾向得分计算"""
    from src.confounding_control import get_confounding_controller

    controller = get_confounding_controller()
    score = controller.compute_propensity_score(
        treatment={"market_return": 0.01, "industry_return": 0.02},
        control_variables=["market_return", "industry_return"],
    )

    assert 0 <= score <= 1
