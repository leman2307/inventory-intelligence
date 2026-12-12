
import pytest

from rules import (
    calculate_average_consumption,
    predict_stock_depletion,
    detect_anomaly,
    recommend_purchase,
    check_stock_status,
    generate_insights
)


HISTORY = [
    8000, 10000, 9000, 12000,
    11000, 10000, 10000
]


# Average consumption tests

def test_average_consumption():
    assert calculate_average_consumption(HISTORY) == 10000


def test_empty_history():
    assert calculate_average_consumption([]) == 0


# Stock depletion tests

def test_stock_depletion():
    assert predict_stock_depletion(28000, HISTORY) == 2.8


def test_zero_stock():
    assert predict_stock_depletion(0, HISTORY) == 0


def test_depletion_without_history():
    assert predict_stock_depletion(28000, []) is None


def test_zero_consumption():
    assert predict_stock_depletion(28000, [0, 0, 0]) is None


# Anomaly detection tests

def test_high_consumption_anomaly():
    result = detect_anomaly(HISTORY, 14000)

    assert result["is_anomaly"] is True
    assert result["deviation_percentage"] == 40


def test_normal_consumption():
    result = detect_anomaly(HISTORY, 11000)

    assert result["is_anomaly"] is False


def test_anomaly_threshold_boundary():
    result = detect_anomaly(HISTORY, 12000)

    assert result["is_anomaly"] is False


def test_anomaly_without_history():
    result = detect_anomaly([], 14000)

    assert result["is_anomaly"] is None


# Purchase recommendation tests

def test_purchase_recommendation():
    result = recommend_purchase(28000, HISTORY)

    assert result["expected_demand"] == 70000
    assert result["recommended_quantity"] == 42000


def test_sufficient_stock():
    result = recommend_purchase(100000, HISTORY)

    assert result["recommended_quantity"] == 0


def test_purchase_without_history():
    result = recommend_purchase(28000, [])

    assert result["recommended_quantity"] is None


# Stock status tests

@pytest.mark.parametrize(
    "stock, expected_status",
    [
        (0, "OUT_OF_STOCK"),
        (4000, "CRITICAL"),
        (5000, "CRITICAL"),
        (8000, "CRITICAL"),
        (28000, "WARNING"),
        (30000, "WARNING"),
        (80000, "HEALTHY")
    ]
)
def test_stock_status(stock, expected_status):
    result = check_stock_status(
        stock, 5000, HISTORY
    )

    assert result["status"] == expected_status


def test_unknown_stock_status():
    result = check_stock_status(28000, 5000, [])

    assert result["status"] == "UNKNOWN"


# Unified intelligence test

def test_generate_insights():
    result = generate_insights(
        product_name="Milk",
        current_stock=28000,
        minimum_threshold=5000,
        history=HISTORY,
        today_consumption=14000,
        unit="ml"
    )

    assert result["product_name"] == "Milk"
    assert result["days_remaining"] == 2.8
    assert result["stock_status"]["status"] == "WARNING"
    assert result["anomaly"]["is_anomaly"] is True
    assert result["purchase_recommendation"]["recommended_quantity"] == 42000
