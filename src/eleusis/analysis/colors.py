"""Color scheme utilities for analysis plots."""

import logging
from dataclasses import dataclass
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

# Fallback color for unknown models
DEFAULT_COLOR = "#888888"

# Providers that indicate open-source models
OPEN_PROVIDERS = {"huggingface"}


@dataclass
class ModelStyle:
    """Complete visual style for a model in charts."""
    color: str
    marker: str         # "o" (closed) or "*" (open)
    linestyle: str      # "-", "--", ":"
    is_open: bool
    provider: str
    provider_group: str
    markersize: float   # for line charts
    scatter_size: float  # for scatter plots


def _make_model_style(
    color: str, marker: str, linestyle: str,
    is_open: bool, provider: str, provider_group: str,
) -> ModelStyle:
    """Create ModelStyle with auto-computed marker sizes."""
    if marker == "*":
        markersize = 12.0
        scatter_size = 180.0
    else:
        markersize = 8.0
        scatter_size = 100.0
    return ModelStyle(
        color=color, marker=marker, linestyle=linestyle,
        is_open=is_open, provider=provider, provider_group=provider_group,
        markersize=markersize, scatter_size=scatter_size,
    )


_DEFAULT_STYLE = _make_model_style(
    DEFAULT_COLOR, "o", "-", False, "unknown", "unknown",
)


def load_model_metadata() -> dict[str, dict]:
    """Load model metadata from models.yaml.

    Returns dict mapping model_key to {color, is_open, provider, marker, linestyle, provider_group}.
    """
    models_path = Path(__file__).parent.parent.parent.parent / "models.yaml"
    if not models_path.exists():
        logger.warning(f"models.yaml not found at {models_path}")
        return {}

    with open(models_path) as f:
        models = yaml.safe_load(f)

    metadata = {}
    for model_key, config in models.items():
        if isinstance(config, dict):
            provider = config.get("provider", "")
            metadata[model_key] = {
                "color": config.get("color", DEFAULT_COLOR),
                "is_open": provider in OPEN_PROVIDERS,
                "provider": provider,
                "marker": config.get("marker", "o"),
                "linestyle": config.get("linestyle", "-"),
                "provider_group": config.get("provider_group", provider),
            }
    return metadata


def load_model_colors() -> dict[str, str]:
    """Load model colors from models.yaml."""
    models_path = Path(__file__).parent.parent.parent.parent / "models.yaml"
    if not models_path.exists():
        logger.warning(f"models.yaml not found at {models_path}")
        return {}

    with open(models_path) as f:
        models = yaml.safe_load(f)

    colors = {}
    for model_key, config in models.items():
        if isinstance(config, dict) and "color" in config:
            colors[model_key] = config["color"]
    return colors


def normalize_model_name(name: str) -> str:
    """Normalize model name for matching (lowercase, strip whitespace, replace spaces)."""
    return name.lower().strip().replace(" ", "-").replace("_", "-")


def _fuzzy_match(model_name: str, metadata: dict[str, dict]) -> dict | None:
    """Find best matching metadata entry for a model name.

    Tries exact match, then normalized match, then substring match.
    """
    if model_name in metadata:
        return metadata[model_name]

    normalized = normalize_model_name(model_name)
    for key, meta in metadata.items():
        if normalize_model_name(key) == normalized:
            return meta

    for key, meta in metadata.items():
        norm_key = normalize_model_name(key)
        if norm_key in normalized or normalized in norm_key:
            return meta

    return None


def get_model_color(model_name: str, model_colors: dict[str, str]) -> str:
    """Get color for a model name with fuzzy matching.

    Tries exact match first, then normalized match, then substring match.
    """
    # Exact match
    if model_name in model_colors:
        return model_colors[model_name]

    # Normalized exact match
    normalized = normalize_model_name(model_name)
    for key, color in model_colors.items():
        if normalize_model_name(key) == normalized:
            return color

    # Substring match (model name contains key or vice versa)
    for key, color in model_colors.items():
        norm_key = normalize_model_name(key)
        if norm_key in normalized or normalized in norm_key:
            return color

    logger.debug(f"No color found for model '{model_name}', using default")
    return DEFAULT_COLOR


def get_model_style(model_name: str, metadata: dict[str, dict]) -> ModelStyle:
    """Get full visual style for a model name with fuzzy matching."""
    meta = _fuzzy_match(model_name, metadata)
    if meta is None:
        logger.debug(f"No style found for model '{model_name}', using default")
        return _DEFAULT_STYLE
    return _make_model_style(
        color=meta["color"],
        marker=meta.get("marker", "o"),
        linestyle=meta.get("linestyle", "-"),
        is_open=meta["is_open"],
        provider=meta["provider"],
        provider_group=meta.get("provider_group", meta["provider"]),
    )


def get_style_map(model_names: list[str], metadata: dict[str, dict]) -> dict[str, ModelStyle]:
    """Build style map for a list of model names."""
    return {name: get_model_style(name, metadata) for name in model_names}


def get_color_map(model_names: list[str], model_colors: dict[str, str]) -> dict[str, str]:
    """Build color map for a list of model names."""
    return {name: get_model_color(name, model_colors) for name in model_names}
