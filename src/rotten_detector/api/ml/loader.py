import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import cast

import torch
from huggingface_hub import hf_hub_download
from torch import nn
from torchvision import models

from rotten_detector.api.config import Settings
from rotten_detector.api.ml.catalog import WEIGHT_FILES, resolve_model_name

logger = logging.getLogger("rotten_detector")


@dataclass(frozen=True)
class LoadedModel:
    name: str
    model: nn.Module
    classes: list[str]
    device: torch.device


def select_device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def build_model(name: str, num_classes: int) -> nn.Module:
    if name == "resnet18":
        model = models.resnet18(weights=None)
        model.fc = nn.Linear(model.fc.in_features, num_classes)
        return cast(nn.Module, model)
    if name == "vgg11_bn":
        model = models.vgg11_bn(weights=None)
        classifier = cast(nn.Linear, model.classifier[6])
        model.classifier[6] = nn.Linear(classifier.in_features, num_classes)
        return cast(nn.Module, model)
    if name == "alexnet":
        model = models.alexnet(weights=None)
        classifier = cast(nn.Linear, model.classifier[6])
        model.classifier[6] = nn.Linear(classifier.in_features, num_classes)
        return cast(nn.Module, model)
    raise ValueError(f"unknown model architecture: {name}")


def load_classes(path: Path) -> list[str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    classes = payload["classes"]
    if not isinstance(classes, list) or not classes:
        raise ValueError("classes.json must contain a non-empty classes list")
    return [str(item) for item in classes]


def load_model(settings: Settings) -> LoadedModel:
    model_name, used_default = resolve_model_name(settings.model_name)
    if used_default:
        logger.info("MODEL_NAME is not set, using default model %s", model_name)

    repo_id = settings.hf_repo_id
    weights_path = Path(
        hf_hub_download(repo_id=repo_id, filename=WEIGHT_FILES[model_name])
    )
    classes_path = Path(hf_hub_download(repo_id=repo_id, filename="classes.json"))
    classes = load_classes(classes_path)

    device = select_device()
    model = build_model(model_name, num_classes=len(classes))
    state_dict = torch.load(weights_path, map_location=device, weights_only=True)
    model.load_state_dict(state_dict)
    model.to(device)
    model.eval()

    logger.info(
        "loaded model %s from %s on %s, classes: %d",
        model_name,
        repo_id,
        device,
        len(classes),
    )
    return LoadedModel(
        name=model_name,
        model=model,
        classes=classes,
        device=device,
    )
