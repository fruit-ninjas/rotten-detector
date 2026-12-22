import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import wraps
from io import BytesIO
from typing import ParamSpec

import torch
from PIL import Image
from torchvision import transforms

from rotten_detector.api.ml.loader import LoadedModel

P = ParamSpec("P")

IMG_SIZE = 224
REVIEW_THRESHOLD = 0.7
EVAL_TRANSFORM = transforms.Compose(
    [
        transforms.Resize((IMG_SIZE, IMG_SIZE)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ]
)


@dataclass(frozen=True)
class InferenceResult:
    model_name: str
    label: str
    product: str | None
    state: str | None
    confidence: float
    needs_review: bool
    latency_ms: int


def split_label(label: str) -> tuple[str | None, str | None]:
    if label == "extra":
        return None, None
    product, state = label.rsplit("_", 1)
    return product, state


def open_image(image: Image.Image | bytes) -> Image.Image:
    if isinstance(image, bytes):
        with Image.open(BytesIO(image)) as opened:
            return opened.convert("RGB")
    return image.convert("RGB")


def measure_latency(
    func: Callable[P, InferenceResult],
) -> Callable[P, InferenceResult]:
    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> InferenceResult:
        started = time.perf_counter()
        result = func(*args, **kwargs)
        latency_ms = int((time.perf_counter() - started) * 1000)
        return replace(result, latency_ms=latency_ms)

    return wrapper


@measure_latency
def predict(loaded: LoadedModel, image: Image.Image | bytes) -> InferenceResult:
    tensor = EVAL_TRANSFORM(open_image(image)).unsqueeze(0).to(loaded.device)

    with torch.no_grad():
        logits = loaded.model(tensor)
        probabilities = torch.softmax(logits, dim=1)[0]
        index = int(probabilities.argmax().item())
        confidence = float(probabilities[index].item())

    label = loaded.classes[index]
    product, state = split_label(label)

    return InferenceResult(
        model_name=loaded.name,
        label=label,
        product=product,
        state=state,
        confidence=confidence,
        needs_review=confidence < REVIEW_THRESHOLD,
        latency_ms=0,
    )
