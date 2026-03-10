# Phase 3: Advanced Animation + Polish - Research

**Researched:** 2026-03-10
**Domain:** WAN 2.2 video generation, character consistency (IP-Adapter/ControlNet), RAG, YouTube API, n8n MCP
**Confidence:** MEDIUM

## Summary

Phase 3 covers five distinct technical domains: (1) WAN 2.2 image-to-video generation via ComfyUI, (2) character consistency using IP-Adapter reference images, (3) a RAG knowledge base for Hindi cultural context, (4) YouTube upload and thumbnail generation, and (5) exposing n8n workflows as MCP tools for AI agents.

The existing codebase has a well-structured ComfyUI integration (`app/services/comfyui.py`) that loads JSON workflow templates and queues them via HTTP API. WAN 2.2 and IP-Adapter workflows follow the same pattern -- they are JSON workflow files submitted to ComfyUI's `/prompt` endpoint. The pipeline (`app/services/pipeline.py`) already manages GPU sequencing, which is critical since WAN 2.2 video generation is extremely VRAM-hungry.

**Primary recommendation:** Add new ComfyUI workflow JSON files for WAN 2.2 I2V and IP-Adapter character consistency, extend the existing `comfyui.py` service to support them, build RAG on SQLite FTS5 (already in the stack), use `google-api-python-client` for YouTube upload, and leverage n8n's built-in MCP Server Trigger node (v1.88.0+).

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| ANIM-02 | Full AI motion animation via WAN 2.2 I2V in ComfyUI | WAN 2.2 workflow templates, model selection, VRAM management |
| ANIM-03 | User chooses Ken Burns draft vs WAN 2.2 full animation | UI toggle, pipeline branching at animation stage |
| IMAG-02 | Character consistency via IP-Adapter/ControlNet reference images | IP-Adapter workflow template, reference image passing |
| IMAG-03 | Generate character reference sheet from user description | Initial txt2img with character sheet prompt, store as reference |
| VIDO-03 | Direct YouTube upload via YouTube Data API v3 | google-api-python-client, OAuth 2.0, resumable upload |
| VIDO-04 | YouTube thumbnail from best scene with Hindi title overlay | Pillow text overlay with Devanagari font, thumbnails.set API |
| ORCH-03 | n8n MCP server exposes workflows as tools for AI agents | n8n MCP Server Trigger node (built-in v1.88.0+) |
| RAG-01 | Page-index vectorless database for story templates and cultural references | SQLite FTS5 (already in stack), pocketsearch or raw FTS5 |
| RAG-02 | RAG-retrieved context enriches Ollama scene descriptions | FTS5 query before scene planning, inject context into Ollama prompt |
| RAG-03 | Knowledge base grows over time as users create content | Store generated scenes/prompts back into FTS5 tables |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| ComfyUI | latest | WAN 2.2 I2V + IP-Adapter workflows | Already in stack, JSON API workflow pattern established |
| WAN 2.2 I2V models | FP8 or GGUF | Image-to-video generation | Best open-source I2V model, runs in ComfyUI |
| IP-Adapter | SDXL | Character face/style consistency | Standard approach for reference-image consistency |
| google-api-python-client | 2.x | YouTube Data API v3 | Official Google client library |
| google-auth-oauthlib | 1.x | OAuth 2.0 for YouTube | Required for YouTube upload scope |
| SQLite FTS5 | built-in | RAG knowledge base | Already using SQLite, zero new dependencies |
| Pillow | existing | Thumbnail generation with text overlay | Already in requirements.txt |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| ComfyUI-GGUF | latest | GGUF model loading for low VRAM | If GPU has less than 24GB VRAM |
| ComfyUI-VideoHelperSuite | latest | Video frame I/O in ComfyUI | Required for WAN 2.2 video output |
| ComfyUI-KJNodes | latest | Utility nodes for workflows | Helpful for complex workflow routing |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| SQLite FTS5 | PageIndex | PageIndex is LLM-reasoning-based RAG with higher accuracy but adds complexity; FTS5 is simpler and already in stack |
| IP-Adapter | LoRA training | LoRA gives better consistency but requires per-character training time; IP-Adapter is zero-shot |
| google-api-python-client | httpx direct | Client library handles resumable uploads, auth refresh, error retry |

**Installation:**
```bash
pip install google-api-python-client google-auth-oauthlib google-auth-httplib2
```

ComfyUI custom nodes (install in ComfyUI/custom_nodes/):
```bash
cd ComfyUI/custom_nodes
git clone https://github.com/comfyanonymous/ComfyUI_bitsandbytes_NF4
git clone https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite
git clone https://github.com/city96/ComfyUI-GGUF  # if using GGUF models
```

WAN 2.2 models (place in ComfyUI/models/):
- `diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors` (or GGUF equivalent)
- `clip/umt5_xxl_fp8_e4m3fn_scaled.safetensors`
- `vae/wan_2.1_vae.safetensors`

IP-Adapter models:
- `models/ipadapter/ip-adapter-faceid-sdxl.bin`
- `models/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors`

## Architecture Patterns

### Recommended Project Structure
```
app/services/
    comfyui.py          # Extended: add wan22_i2v and ip_adapter workflow builders
    animation.py        # Extended: add WAN 2.2 animation option alongside Ken Burns
    character.py        # NEW: character reference sheet generation + consistency
    rag.py              # NEW: SQLite FTS5 knowledge base for cultural context
    youtube.py          # NEW: YouTube upload + thumbnail generation
comfyui_workflows/
    txt2img.json        # Existing
    wan22_i2v.json      # NEW: WAN 2.2 image-to-video workflow
    ip_adapter_ref.json # NEW: IP-Adapter character consistency workflow
    char_sheet.json     # NEW: Character reference sheet generation workflow
```

### Pattern 1: ComfyUI Workflow Extension
**What:** Add new JSON workflow templates following established pattern in comfyui.py
**When to use:** Every new ComfyUI capability (WAN 2.2, IP-Adapter)
**Example:**
```python
# Follow existing pattern from comfyui.py
_WAN22_WORKFLOW_PATH = Path(__file__).parent.parent.parent / "comfyui_workflows" / "wan22_i2v.json"

def build_wan22_workflow(
    image_path: str,
    prompt: str,
    num_frames: int = 81,  # ~2.7s at 30fps
    seed: int = 42,
) -> dict:
    template = _load_wan22_workflow()
    workflow = copy.deepcopy(template)
    # Set input image node
    workflow["load_image"]["inputs"]["image"] = image_path
    # Set prompt
    workflow["text_encode"]["inputs"]["text"] = prompt
    # Set frame count
    workflow["sampler"]["inputs"]["steps"] = 20
    workflow["sampler"]["inputs"]["num_frames"] = num_frames
    return workflow
```

### Pattern 2: Animation Quality Toggle
**What:** Pipeline branches at animation stage based on user's quality choice
**When to use:** ANIM-03 requirement
**Example:**
```python
# In pipeline.py, at animation stage:
if animation_quality == "wan22":
    video_path = await generate_wan22_video(scene_image_path, scene_prompt)
else:
    video_path = await animate_scene(scene_image_path, duration, effect)
```

### Pattern 3: RAG Context Injection
**What:** Query FTS5 before scene planning, inject results into Ollama prompt
**When to use:** RAG-02 requirement
**Example:**
```python
# Before calling plan_scenes:
cultural_context = rag_service.search("festival Diwali decorations Hindi")
enhanced_prompt = f"{base_prompt}\n\nCultural context:\n{cultural_context}"
scenes = await plan_scenes(story_text, context=enhanced_prompt)
```

### Anti-Patterns to Avoid
- **Loading WAN 2.2 and SD simultaneously:** VRAM will OOM. Unload one before loading the other. ComfyUI handles this if workflows don't reference both.
- **Skipping character reference sheet:** Without a consistent reference image, IP-Adapter results drift per scene.
- **Storing RAG data in a vector DB:** Overkill for this use case. SQLite FTS5 is simpler, local, and already in the stack.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| YouTube upload with resumable chunking | Custom HTTP upload | google-api-python-client MediaFileUpload | Handles retries, chunk size, auth refresh |
| OAuth 2.0 flow | Manual token management | google-auth-oauthlib InstalledAppFlow | Token refresh, storage, scope management |
| Video frame extraction/encoding | Manual ffmpeg frame piping | ComfyUI-VideoHelperSuite nodes | Handles format conversion, frame counting |
| Full-text search | Custom indexing | SQLite FTS5 | BM25 ranking, tokenization, boolean queries built-in |
| Hindi text rendering on images | Custom font rendering | Pillow ImageDraw with Devanagari font | Already using NotoSansDevanagari-Bold.ttf in project |

## Common Pitfalls

### Pitfall 1: WAN 2.2 VRAM Exhaustion
**What goes wrong:** WAN 2.2 14B model needs 20-24GB VRAM at FP8. Running alongside SD checkpoints causes OOM.
**Why it happens:** ComfyUI caches loaded models. If txt2img SD model is cached when WAN 2.2 loads, both compete for VRAM.
**How to avoid:** Use ComfyUI's model unloading (`--lowvram` flag) or explicitly free VRAM between stages. The existing sequential GPU management in pipeline.py helps but needs explicit model unloading between image gen and video gen stages.
**Warning signs:** CUDA out-of-memory errors, frozen ComfyUI process.

### Pitfall 2: YouTube OAuth Token Expiry
**What goes wrong:** OAuth tokens expire after 1 hour. Long video uploads fail mid-upload.
**Why it happens:** Access tokens have short TTL; refresh token must be used.
**How to avoid:** Use `google-auth-oauthlib`'s `Credentials` with automatic refresh. Store refresh token in settings/DB.
**Warning signs:** 401 errors partway through upload.

### Pitfall 3: YouTube Upload Requires Verified Channel
**What goes wrong:** Custom thumbnails require a verified YouTube channel. Upload quota is 10,000 units/day by default.
**Why it happens:** Google restricts new API projects. Need to request quota increase for production use.
**How to avoid:** Document OAuth setup requirements clearly. Test with small videos first. Handle quota errors gracefully.
**Warning signs:** 403 forbidden on thumbnail set, quota exceeded errors.

### Pitfall 4: IP-Adapter Weight Too High
**What goes wrong:** Setting IP-Adapter weight too high (>0.8) makes all scenes look identical regardless of prompt, losing scene variety.
**Why it happens:** IP-Adapter overrides the text prompt when weight is too strong.
**How to avoid:** Use weight 0.5-0.7 for face consistency while allowing scene variation. Expose weight as a config setting.
**Warning signs:** All scenes look like copies of the reference image with no variation.

### Pitfall 5: WAN 2.2 Video Duration Mismatch
**What goes wrong:** WAN 2.2 generates fixed-length clips (~2-4 seconds). Scene audio may be longer.
**Why it happens:** WAN 2.2 generates a fixed number of frames (typically 81 frames = 2.7s at 30fps).
**How to avoid:** For longer scenes, either: (a) loop/slow the generated video, (b) generate multiple clips and concatenate, or (c) blend WAN 2.2 output with Ken Burns for the remainder.
**Warning signs:** Audio extends beyond video, awkward cuts.

## Code Examples

### YouTube Upload Service
```python
# Source: Google YouTube Data API v3 official docs
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def get_youtube_service(client_secrets_path: str, token_path: str):
    flow = InstalledAppFlow.from_client_secrets_file(client_secrets_path, SCOPES)
    credentials = flow.run_local_server(port=0)
    return build("youtube", "v3", credentials=credentials)

def upload_video(youtube, file_path: str, title: str, description: str):
    body = {
        "snippet": {"title": title, "description": description, "categoryId": "22"},
        "status": {"privacyStatus": "private"},
    }
    media = MediaFileUpload(file_path, mimetype="video/mp4", resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    return response["id"]

def set_thumbnail(youtube, video_id: str, thumbnail_path: str):
    request = youtube.thumbnails().set(
        videoId=video_id,
        media_body=MediaFileUpload(thumbnail_path, mimetype="image/jpeg"),
    )
    return request.execute()
```

### Thumbnail Generation with Hindi Title
```python
# Source: Pillow docs + existing project pattern (font_path in config.py)
from PIL import Image, ImageDraw, ImageFont

def generate_thumbnail(image_path: str, title_text: str, output_path: str):
    img = Image.open(image_path).resize((1280, 720))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(settings.font_path, size=72)
    # Dark overlay for text readability
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 128))
    img = Image.alpha_composite(img.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(img)
    # Center Hindi title
    bbox = draw.textbbox((0, 0), title_text, font=font)
    x = (1280 - (bbox[2] - bbox[0])) // 2
    y = 720 - 150
    draw.text((x, y), title_text, font=font, fill="white")
    img.convert("RGB").save(output_path, "JPEG", quality=95)
```

### SQLite FTS5 RAG Service
```python
import sqlite3

def init_rag_db(db_path: str):
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS cultural_knowledge
        USING fts5(category, title, content, tags)
    """)
    conn.commit()
    conn.close()

def search_cultural_context(db_path: str, query: str, limit: int = 5) -> list[dict]:
    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        "SELECT title, content, rank FROM cultural_knowledge WHERE cultural_knowledge MATCH ? ORDER BY rank LIMIT ?",
        (query, limit)
    ).fetchall()
    conn.close()
    return [{"title": r[0], "content": r[1], "rank": r[2]} for r in rows]

def add_knowledge(db_path: str, category: str, title: str, content: str, tags: str):
    conn = sqlite3.connect(db_path)
    conn.execute(
        "INSERT INTO cultural_knowledge(category, title, content, tags) VALUES (?, ?, ?, ?)",
        (category, title, content, tags)
    )
    conn.commit()
    conn.close()
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| AnimateDiff for I2V | WAN 2.2 I2V | Feb 2026 | Much higher quality motion, native ComfyUI support |
| LoRA training per character | IP-Adapter FaceID zero-shot | 2024-2025 | No training needed, works with single reference image |
| Vector DB (ChromaDB, Pinecone) | SQLite FTS5 / PageIndex | 2025-2026 | Simpler stack, no embedding model needed, local-only |
| Manual YouTube upload | YouTube Data API v3 | Stable | Programmatic upload with metadata |
| Custom MCP server code | n8n MCP Server Trigger node | n8n v1.88.0 (2025) | Built-in, no external package needed |

## Open Questions

1. **GPU VRAM for WAN 2.2**
   - What we know: 14B FP8 needs ~24GB VRAM, GGUF can reduce to 8-12GB
   - What's unclear: User's exact GPU specs and available VRAM
   - Recommendation: Support both FP8 and GGUF via config setting, default to GGUF for safety

2. **WAN 2.2 video length vs scene duration**
   - What we know: WAN 2.2 generates ~2-4s clips per run
   - What's unclear: Best strategy for scenes with longer audio (10-30s)
   - Recommendation: Generate short WAN 2.2 clip for key moment, pad with Ken Burns for remainder

3. **YouTube API quota and OAuth setup complexity**
   - What we know: Requires Google Cloud project, OAuth consent screen, client secrets
   - What's unclear: Whether user wants full OAuth flow or simpler API key approach
   - Recommendation: Implement OAuth flow but make YouTube upload optional -- video can always be downloaded locally

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio |
| Config file | Standard pytest discovery |
| Quick run command | `pytest tests/ -x --timeout=30` |
| Full suite command | `pytest tests/ -v` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ANIM-02 | WAN 2.2 workflow builds correct JSON | unit | `pytest tests/test_wan22.py -x` | No - Wave 0 |
| ANIM-03 | Pipeline branches on quality setting | unit | `pytest tests/test_pipeline_v3.py::test_quality_toggle -x` | No - Wave 0 |
| IMAG-02 | IP-Adapter workflow includes reference image | unit | `pytest tests/test_character.py::test_ip_adapter_workflow -x` | No - Wave 0 |
| IMAG-03 | Character sheet generation workflow | unit | `pytest tests/test_character.py::test_char_sheet -x` | No - Wave 0 |
| VIDO-03 | YouTube upload service calls API correctly | unit | `pytest tests/test_youtube.py::test_upload -x` | No - Wave 0 |
| VIDO-04 | Thumbnail has Hindi text overlay at correct position | unit | `pytest tests/test_youtube.py::test_thumbnail -x` | No - Wave 0 |
| ORCH-03 | n8n MCP configuration is valid | smoke | Manual - verify n8n MCP Server Trigger node | N/A |
| RAG-01 | FTS5 table creates and queries correctly | unit | `pytest tests/test_rag.py::test_fts5_crud -x` | No - Wave 0 |
| RAG-02 | RAG context injected into scene planning prompt | unit | `pytest tests/test_rag.py::test_context_injection -x` | No - Wave 0 |
| RAG-03 | Generated content stored back to knowledge base | unit | `pytest tests/test_rag.py::test_knowledge_growth -x` | No - Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/ -x --timeout=30`
- **Per wave merge:** `pytest tests/ -v`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_wan22.py` -- covers ANIM-02, ANIM-03
- [ ] `tests/test_character.py` -- covers IMAG-02, IMAG-03
- [ ] `tests/test_youtube.py` -- covers VIDO-03, VIDO-04
- [ ] `tests/test_rag.py` -- covers RAG-01, RAG-02, RAG-03
- [ ] `tests/test_pipeline_v3.py` -- covers ANIM-03 pipeline branching

## Sources

### Primary (HIGH confidence)
- Google YouTube Data API v3 official docs -- upload, thumbnails.set
- SQLite FTS5 official docs -- virtual table syntax, BM25 ranking
- Existing codebase (`app/services/comfyui.py`) -- established JSON workflow pattern

### Secondary (MEDIUM confidence)
- [WAN 2.2 ComfyUI tutorials](https://civitai.com/articles/18271/step-by-step-guide-series-comfyui-wan-22-img-to-video) -- model files, workflow structure, VRAM requirements
- [ComfyUI character consistency guide](https://apatero.com/blog/comfyui-character-consistency-advanced-workflows-2026) -- IP-Adapter + ControlNet patterns
- [n8n MCP Server setup](https://itnext.io/how-to-start-your-own-mcp-server-with-n8n-c8413dffd9a6) -- built-in MCP Server Trigger node (v1.88.0+)
- [n8n MCP bridge package](https://playbooks.com/mcp/masseater/n8n-mcp-server) -- standalone MCP server option

### Tertiary (LOW confidence)
- WAN 2.2 GGUF VRAM figures (8-12GB) -- community-reported, not officially benchmarked
- IP-Adapter weight recommendations (0.5-0.7) -- community best practice, varies by model

## Metadata

**Confidence breakdown:**
- Standard stack: MEDIUM - ComfyUI workflow pattern is proven in codebase, but WAN 2.2 and IP-Adapter specifics need workflow JSON validation
- Architecture: HIGH - follows established patterns from Phase 1-2
- Pitfalls: MEDIUM - VRAM and duration issues are well-documented, YouTube quota less so

**Research date:** 2026-03-10
**Valid until:** 2026-04-10 (WAN 2.2 ecosystem moving fast, check for updates)
