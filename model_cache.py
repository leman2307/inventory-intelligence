
import hashlib
import logging

from threading import Lock, BoundedSemaphore
from collections import OrderedDict
from contextlib import contextmanager

import pandas as pd

from live_forecasting import train_best_model


logger = logging.getLogger(__name__)

MODEL_CACHE = OrderedDict()

CACHE_LOCK = Lock()

ITEM_LOCKS = {}

MAX_CACHE_SIZE = 128

MAX_CONCURRENT_TRAINING = 2

TRAINING_SEMAPHORE = BoundedSemaphore(
    MAX_CONCURRENT_TRAINING
)

CACHE_GENERATION = 0


def get_history_signature(history):

    normalized = history[
        ["date", "consumption"]
    ].sort_values("date")

    hashed = pd.util.hash_pandas_object(
        normalized,
        index=False
    )

    return hashlib.sha256(
        hashed.values.tobytes()
    ).hexdigest()


@contextmanager
def item_lock(key):

    with CACHE_LOCK:

        if key not in ITEM_LOCKS:

            ITEM_LOCKS[key] = {
                "lock": Lock(),
                "users": 0
            }

        entry = ITEM_LOCKS[key]
        entry["users"] += 1

    try:

        with entry["lock"]:
            yield

    finally:

        with CACHE_LOCK:

            entry["users"] -= 1

            if entry["users"] == 0:
                ITEM_LOCKS.pop(key, None)


def get_cached_model(
    business_id,
    inventory_id,
    history,
    analysis_date
):

    key = (business_id, inventory_id)

    signature = get_history_signature(history)

    with item_lock(key):

        with CACHE_LOCK:

            cached = MODEL_CACHE.get(key)

            if (
                cached is not None
                and cached["training_date"] == analysis_date
                and cached["signature"] == signature
            ):

                MODEL_CACHE.move_to_end(key)

                logger.info(
                    "Cache hit: business=%s inventory=%s",
                    business_id,
                    inventory_id
                )

                return cached["bundle"]

            generation = CACHE_GENERATION

        logger.info(
            "Cache miss: business=%s inventory=%s",
            business_id,
            inventory_id
        )

        with TRAINING_SEMAPHORE:

            bundle = train_best_model(history)

        with CACHE_LOCK:

            if generation == CACHE_GENERATION:

                MODEL_CACHE[key] = {
                    "training_date": analysis_date,
                    "signature": signature,
                    "bundle": bundle
                }

                MODEL_CACHE.move_to_end(key)

                while len(MODEL_CACHE) > MAX_CACHE_SIZE:

                    MODEL_CACHE.popitem(last=False)

        return bundle


def clear_model_cache():

    global CACHE_GENERATION

    with CACHE_LOCK:

        MODEL_CACHE.clear()

        CACHE_GENERATION += 1
