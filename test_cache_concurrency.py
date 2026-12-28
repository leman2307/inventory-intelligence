
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Lock, Barrier
from datetime import date
from unittest.mock import Mock

import pandas as pd
import pytest

import model_cache


@pytest.fixture(autouse=True)
def reset_cache():

    model_cache.clear_model_cache()

    yield

    model_cache.clear_model_cache()


@pytest.fixture
def history():

    return pd.DataFrame({
        "date": pd.date_range(
            "2026-09-01",
            periods=90
        ),
        "consumption": [3000.0] * 90
    })


def test_same_item_trains_only_once(
    monkeypatch,
    history
):

    trainer = Mock(
        return_value={"method": "weekday"}
    )

    monkeypatch.setattr(
        model_cache,
        "train_best_model",
        trainer
    )

    barrier = Barrier(8)

    def request():

        barrier.wait(timeout=5)

        return model_cache.get_cached_model(
            business_id=1,
            inventory_id=1,
            history=history,
            analysis_date=date(2026, 12, 14)
        )

    with ThreadPoolExecutor(
        max_workers=8
    ) as executor:

        futures = [
            executor.submit(request)
            for _ in range(8)
        ]

        results = [
            future.result(timeout=10)
            for future in futures
        ]

    assert trainer.call_count == 1

    assert all(
        result["method"] == "weekday"
        for result in results
    )

    assert len(model_cache.MODEL_CACHE) == 1
    assert len(model_cache.ITEM_LOCKS) == 0


def test_different_items_train_concurrently(
    monkeypatch,
    history
):

    barrier = Barrier(2)

    def fake_train(data):

        barrier.wait(timeout=5)

        return {"method": "weekday"}

    monkeypatch.setattr(
        model_cache,
        "train_best_model",
        fake_train
    )

    def request(inventory_id):

        return model_cache.get_cached_model(
            business_id=1,
            inventory_id=inventory_id,
            history=history,
            analysis_date=date(2026, 12, 14)
        )

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        first = executor.submit(request, 1)
        second = executor.submit(request, 2)

        first.result(timeout=10)
        second.result(timeout=10)

    assert len(model_cache.MODEL_CACHE) == 2
    assert len(model_cache.ITEM_LOCKS) == 0


def test_cache_hit_during_other_training(
    monkeypatch,
    history
):

    trainer = Mock(
        return_value={"method": "weekday"}
    )

    monkeypatch.setattr(
        model_cache,
        "train_best_model",
        trainer
    )

    analysis_date = date(2026, 12, 14)

    model_cache.get_cached_model(
        1, 1, history, analysis_date
    )

    started = Event()
    release = Event()

    def slow_train(data):

        started.set()

        if not release.wait(timeout=10):
            raise TimeoutError("Training timed out")

        return {"method": "weekday"}

    monkeypatch.setattr(
        model_cache,
        "train_best_model",
        slow_train
    )

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        training = executor.submit(
            model_cache.get_cached_model,
            1, 2, history, analysis_date
        )

        try:

            assert started.wait(timeout=5)

            cached = executor.submit(
                model_cache.get_cached_model,
                1, 1, history, analysis_date
            )

            result = cached.result(timeout=3)

            assert result["method"] == "weekday"

        finally:

            release.set()

        training.result(timeout=10)


def test_lock_cleanup_after_training_error(
    monkeypatch,
    history
):

    trainer = Mock(
        side_effect=RuntimeError(
            "Training failed"
        )
    )

    monkeypatch.setattr(
        model_cache,
        "train_best_model",
        trainer
    )

    with pytest.raises(RuntimeError):

        model_cache.get_cached_model(
            1,
            1,
            history,
            date(2026, 12, 14)
        )

    assert len(model_cache.ITEM_LOCKS) == 0
    assert len(model_cache.MODEL_CACHE) == 0


def test_clear_cache_during_training(
    monkeypatch,
    history
):

    started = Event()
    release = Event()

    def slow_train(data):

        started.set()

        if not release.wait(timeout=10):
            raise TimeoutError("Training timed out")

        return {"method": "weekday"}

    monkeypatch.setattr(
        model_cache,
        "train_best_model",
        slow_train
    )

    with ThreadPoolExecutor(
        max_workers=2
    ) as executor:

        future = executor.submit(
            model_cache.get_cached_model,
            1,
            1,
            history,
            date(2026, 12, 14)
        )

        try:

            assert started.wait(timeout=5)

            clearing = executor.submit(
                model_cache.clear_model_cache
            )

            clearing.result(timeout=3)

        finally:

            release.set()

        future.result(timeout=10)

    assert len(model_cache.MODEL_CACHE) == 0
    assert len(model_cache.ITEM_LOCKS) == 0
