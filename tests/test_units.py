from collections.abc import Callable
from uuid import UUID

import pytest
import torch

from rotten_detector.api.middleware.request_id import resolve_request_id
from rotten_detector.api.ml.catalog import resolve_model_name
from rotten_detector.api.ml.inference import predict, split_label
from rotten_detector.api.ml.loader import LoadedModel


def test_split_label_product_and_state() -> None:
    assert split_label("bananas_accepted") == ("bananas", "accepted")


def test_split_label_extra() -> None:
    assert split_label("extra") == (None, None)


def test_resolve_model_name_default() -> None:
    assert resolve_model_name(None) == ("resnet18", True)
    assert resolve_model_name("") == ("resnet18", True)
    assert resolve_model_name("   ") == ("resnet18", True)


def test_resolve_model_name_alias() -> None:
    assert resolve_model_name("resnet") == ("resnet18", False)


def test_resolve_model_name_unknown() -> None:
    with pytest.raises(ValueError, match="unknown MODEL_NAME"):
        resolve_model_name("unknown-net")


def test_resolve_request_id_keeps_non_empty_value() -> None:
    assert resolve_request_id("from-client") == "from-client"


def test_resolve_request_id_generates_for_empty() -> None:
    generated = resolve_request_id("")
    missing = resolve_request_id(None)
    UUID(generated)
    UUID(missing)
    assert generated != missing


def test_predict_needs_review_below_threshold(
    class_names: list[str],
    loaded_model_factory: Callable[[torch.Tensor | None], LoadedModel],
    image_bytes: bytes,
) -> None:
    logits = torch.zeros(len(class_names))
    result = predict(loaded_model_factory(logits), image_bytes)
    assert result.confidence < 0.7
    assert result.needs_review is True


def test_predict_needs_review_at_or_above_threshold(
    class_names: list[str],
    loaded_model_factory: Callable[[torch.Tensor | None], LoadedModel],
    image_bytes: bytes,
) -> None:
    logits = torch.zeros(len(class_names))
    logits[0] = 12.0
    result = predict(loaded_model_factory(logits), image_bytes)
    assert result.confidence >= 0.7
    assert result.needs_review is False
    assert result.label == "bananas_accepted"
