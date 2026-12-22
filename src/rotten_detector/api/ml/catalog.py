DEFAULT_MODEL_NAME = "resnet18"
MODEL_ALIASES = {"resnet": "resnet18"}
WEIGHT_FILES = {
    "resnet18": "resnet18_best.pth",
    "vgg11_bn": "vgg11_bn_best.pth",
    "alexnet": "alexnet_best.pth",
}


def resolve_model_name(raw_name: str | None) -> tuple[str, bool]:
    if raw_name is None or raw_name.strip() == "":
        return DEFAULT_MODEL_NAME, True

    name = raw_name.strip().lower()
    name = MODEL_ALIASES.get(name, name)
    if name not in WEIGHT_FILES:
        allowed = ", ".join(sorted(WEIGHT_FILES))
        raise ValueError(f"unknown MODEL_NAME {raw_name!r}, expected one of: {allowed}")
    return name, False
