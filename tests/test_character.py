"""Tests for IP-Adapter and character sheet workflows."""

from app.services.comfyui import (
    build_ip_adapter_workflow,
    build_char_sheet_workflow,
)


def test_build_ip_adapter_workflow_includes_reference():
    """Verify reference_image_path in workflow."""
    wf = build_ip_adapter_workflow(
        prompt="a warrior", reference_image_path="ref.png"
    )
    found = False
    for node_id, node in wf.items():
        inputs = node.get("inputs", {})
        if inputs.get("image") == "ref.png":
            found = True
    assert found, "reference_image_path not found in workflow"


def test_build_ip_adapter_workflow_weight_range():
    """Verify weight is applied (0.5-0.7 range)."""
    wf = build_ip_adapter_workflow(
        prompt="a warrior", reference_image_path="ref.png", weight=0.6
    )
    found = False
    for node_id, node in wf.items():
        inputs = node.get("inputs", {})
        if "weight" in inputs:
            w = inputs["weight"]
            assert 0.5 <= w <= 0.7, f"Weight {w} outside 0.5-0.7"
            found = True
    assert found, "No weight found in workflow"


def test_build_char_sheet_workflow():
    """Verify character description in prompt."""
    wf = build_char_sheet_workflow(character_description="tall elf warrior")
    found = False
    for node_id, node in wf.items():
        inputs = node.get("inputs", {})
        if "text" in inputs and "tall elf warrior" in inputs["text"]:
            found = True
    assert found, "Character description not in workflow prompt"


def test_char_sheet_prompt_contains_multiview():
    """Verify 'reference sheet' and 'multiple angles' in prompt."""
    wf = build_char_sheet_workflow(character_description="a robot")
    found_ref = False
    found_angles = False
    for node_id, node in wf.items():
        inputs = node.get("inputs", {})
        text = inputs.get("text", "")
        if "reference sheet" in text:
            found_ref = True
        if "multiple angles" in text:
            found_angles = True
    assert found_ref, "'reference sheet' not in prompt"
    assert found_angles, "'multiple angles' not in prompt"
