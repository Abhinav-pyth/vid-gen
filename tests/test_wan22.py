"""Tests for WAN 2.2 workflow building and video generation."""

from app.services.comfyui import (
    build_wan22_workflow,
    build_wan22_workflow as _bw,
)


def test_build_wan22_workflow_sets_image_and_prompt():
    """Verify workflow dict has correct image_path and prompt in node inputs."""
    wf = build_wan22_workflow(image_path="test.png", prompt="a cat running")
    # Find nodes containing image and prompt
    found_image = False
    found_prompt = False
    for node_id, node in wf.items():
        inputs = node.get("inputs", {})
        if inputs.get("image") == "test.png":
            found_image = True
        if inputs.get("text") == "a cat running":
            found_prompt = True
    assert found_image, "image_path not found in any workflow node"
    assert found_prompt, "prompt not found in any workflow node"


def test_build_wan22_workflow_default_frames():
    """Verify num_frames defaults to 81."""
    wf = build_wan22_workflow(image_path="test.png", prompt="test")
    # Find the video combine or sampler node with frame count
    found = False
    for node_id, node in wf.items():
        inputs = node.get("inputs", {})
        if "num_frames" in inputs or "frame_count" in inputs:
            val = inputs.get("num_frames") or inputs.get("frame_count")
            assert val == 81, f"Expected 81 frames, got {val}"
            found = True
    assert found, "No node with frame count found in workflow"


def test_build_wan22_workflow_custom_seed():
    """Verify seed is set correctly."""
    wf = build_wan22_workflow(image_path="test.png", prompt="test", seed=999)
    found = False
    for node_id, node in wf.items():
        inputs = node.get("inputs", {})
        if "seed" in inputs and inputs["seed"] == 999:
            found = True
    assert found, "Custom seed not found in workflow"
