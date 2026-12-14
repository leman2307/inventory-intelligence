
import hashlib
import logging

from threading import Lock
from collections import OrderedDict

import pandas as pd

from live_forecasting import train_best_model


logger = logging.getLogger(__name__)

MODEL_CACHE = OrderedDict()

CACHE_LOCK = Lock()

MAX_CACHE_SIZE = 128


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


def get_cached_model(
    business_id,
    inventory_id,
    history,
    analysis_date
):

    key = (business_id, inventory_id)

    signature = get_history_signature(history)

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

        logger.info(
            "Cache miss: business=%s inventory=%s",
            business_id,
            inventory_id
        )

        bundle = train_best_model(history)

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

    with CACHE_LOCK:

        MODEL_CACHE.clear()
