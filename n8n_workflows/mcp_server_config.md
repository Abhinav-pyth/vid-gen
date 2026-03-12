# n8n MCP Server Trigger Configuration

## Overview

n8n v1.88.0+ includes a built-in MCP Server Trigger node that exposes n8n workflows
as tools accessible by AI agents via the Model Context Protocol (MCP).

This document describes how to configure n8n to expose our video generation pipeline
as MCP-compatible tools.

## Prerequisites

- n8n v1.88.0 or later
- MCP Server Trigger community node enabled in n8n settings
- Pipeline API running at http://localhost:8000

## Setup Steps

### 1. Enable MCP Server Trigger

In n8n Settings > Community Nodes, ensure the MCP Server Trigger node is available.
It is included by default in n8n v1.88.0+.

### 2. Create MCP Workflow: generate_video

Create a new n8n workflow with the following structure:

```
[MCP Server Trigger] -> [HTTP Request] -> [Respond to MCP]
```

**MCP Server Trigger node configuration:**
- Tool Name: `generate_video`
- Description: "Generate a Hindi animated video from a story text"
- Input Schema:
  ```json
  {
    "type": "object",
    "properties": {
      "story_text": {
        "type": "string",
        "description": "The Hindi story text to animate"
      },
      "animation_quality": {
        "type": "string",
        "enum": ["kenburns", "wan22"],
        "default": "kenburns",
        "description": "Animation quality level"
      }
    },
    "required": ["story_text"]
  }
  ```

**HTTP Request node configuration:**
- Method: POST
- URL: `http://localhost:8000/api/projects`
- Body (JSON):
  ```json
  {
    "story_text": "{{ $json.story_text }}",
    "animation_quality": "{{ $json.animation_quality || 'kenburns' }}"
  }
  ```

### 3. Create MCP Workflow: get_project_status

```
[MCP Server Trigger] -> [HTTP Request] -> [Respond to MCP]
```

**MCP Server Trigger node configuration:**
- Tool Name: `get_project_status`
- Description: "Get the status of a video generation project"
- Input Schema:
  ```json
  {
    "type": "object",
    "properties": {
      "project_id": {
        "type": "string",
        "description": "The project ID to check"
      }
    },
    "required": ["project_id"]
  }
  ```

**HTTP Request node configuration:**
- Method: GET
- URL: `http://localhost:8000/api/projects/{{ $json.project_id }}/status`

### 4. Activate Workflows

Activate both workflows in n8n. They will now be available as MCP tools
that any MCP-compatible AI agent can invoke.

## Connecting AI Agents

Point your MCP-compatible AI client (e.g., Claude Desktop, Cursor) to the
n8n MCP server endpoint:

```
http://localhost:5678/mcp
```

The tools `generate_video` and `get_project_status` will be automatically
discovered by the AI agent.

## Testing

1. Open the n8n workflow editor
2. Click "Test" on the MCP Server Trigger node
3. Provide sample input and verify the HTTP request reaches the pipeline API
4. Check that the response is correctly formatted for MCP
