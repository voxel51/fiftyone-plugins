"""
Tests for how ``evaluate_model`` parses ``classes`` and ``mask_targets``.

The form offers the dataset's stored classes and mask targets by name
(``default``, ``gt``, ``pred``). A programmatic caller passes the values
themselves, which must reach the evaluation method.
"""

import importlib.util
import os
from unittest.mock import MagicMock

import pytest


def _load_plugin():
    path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "__init__.py"
    )
    spec = importlib.util.spec_from_file_location("evaluation_plugin", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


plugin = _load_plugin()


@pytest.fixture
def ctx():
    ctx = MagicMock()
    ctx.params = {"gt_field": "ground_truth", "pred_field": "predictions"}
    ctx.dataset.default_classes = ["a", "b"]
    ctx.dataset.classes = {"ground_truth": ["c"], "predictions": ["d"]}
    ctx.dataset.default_mask_targets = {1: "a"}
    ctx.dataset.mask_targets = {
        "ground_truth": {2: "c"},
        "predictions": {3: "d"},
    }
    return ctx


def test_parse_classes_by_name(ctx):
    assert plugin._parse_classes(ctx, "default") == ["a", "b"]
    assert plugin._parse_classes(ctx, "gt") == ["c"]
    assert plugin._parse_classes(ctx, "pred") == ["d"]
    assert plugin._parse_classes(ctx, "other") is None


def test_parse_classes_list(ctx):
    assert plugin._parse_classes(ctx, ["cat", "dog"]) == ["cat", "dog"]
    assert plugin._parse_classes(ctx, ("cat", "dog")) == ["cat", "dog"]


@pytest.mark.parametrize(
    "method_cls",
    ["SimpleClassification", "BinaryClassification", "COCODetection"],
)
def test_classes_list_reaches_the_method(ctx, method_cls):
    params = {"classes": ["cat", "dog"]}
    getattr(plugin, method_cls)("type", "method").parse_parameters(ctx, params)
    assert params["classes"] == ["cat", "dog"]


def test_parse_mask_targets_by_name(ctx):
    assert plugin._parse_mask_targets(ctx, "default") == {1: "a"}
    assert plugin._parse_mask_targets(ctx, "gt") == {2: "c"}
    assert plugin._parse_mask_targets(ctx, "pred") == {3: "d"}
    assert plugin._parse_mask_targets(ctx, "other") is None


def test_parse_mask_targets_dict(ctx):
    # JSON object keys are strings; pixel values are ints
    assert plugin._parse_mask_targets(ctx, {"0": "bg", "1": "fg"}) == {
        0: "bg",
        1: "fg",
    }
    assert plugin._parse_mask_targets(ctx, {0: "bg", 255: "fg"}) == {
        0: "bg",
        255: "fg",
    }
    # RGB mask targets are keyed by hex strings
    assert plugin._parse_mask_targets(ctx, {"#ff0000": "fg"}) == {
        "#ff0000": "fg"
    }


def test_mask_targets_dict_reaches_the_method(ctx):
    params = {"mask_targets": {"0": "bg", "1": "fg"}}
    plugin.SimpleSegmentation("segmentation", "simple").parse_parameters(
        ctx, params
    )
    assert params["mask_targets"] == {0: "bg", 1: "fg"}
