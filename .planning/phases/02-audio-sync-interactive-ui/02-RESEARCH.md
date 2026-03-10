# Phase 2: Audio, Sync, and Interactive UI - Research

**Researched:** 2026-03-10
**Domain:** Hindi TTS, audio mixing, subtitle rendering, SSE progress, scene editing UI
**Confidence:** MEDIUM

## Summary

Phase 2 adds Hindi narration (TTS), background music with ducking, Devanagari subtitle burning, scene preview/edit UI, and real-time progress feedback to the existing pipeline. The core technical challenges are: (1) finding a reliable local Hindi TTS engine, (2) correctly rendering Devanagari subtitles in FFmpeg (known rendering issues with drawtext), and (3) wiring SSE-based progress events through the existing async pipeline.

**Kokoro-ONNX** is the recommended TTS engine -- it is lightweight (runs on CPU via ONNX Runtime), actively maintained, and has native Hindi voice support in v1.0. XTTS-v2 is a fallback but requires more VRAM and has worse out-of-box Hindi quality. For subtitles, ASS format via libass is mandatory since FFmpeg's drawtext breaks Devanagari ligatures. Audio mixing uses pydub for simplicity. SSE uses FastAPI's built-in StreamingResponse.

**Primary recommendation:** Use kokoro-onnx for Hindi TTS, ASS subtitles via libass for Devanagari rendering, pydub for audio mixing/ducking, and FastAPI StreamingResponse for SSE progress.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| AUDIO-01 | Hindi narration from story text using local TTS | kokoro-onnx with Hindi voices (hi_alpha etc.), runs locally on CPU |
| AUDIO-02 | Per-scene audio segments matching animation duration | kokoro-onnx generates per-scene WAVs, duration drives animation length or pad/trim to match |
| AUDIO-03 | Background music mixed with narration, volume ducking | pydub overlay() with dB reduction on music during speech segments |
| AUDIO-04 | Hindi subtitles (Devanagari) burned into video, synced with TTS timestamps | ASS subtitle format + FFmpeg libass filter; Noto Sans Devanagari font |
| INPT-04 | User can preview scenes and re-generate individual scenes | New scene preview UI with edit/regenerate buttons per scene |
| INPT-05 | Real-time progress feedback (SSE/WebSocket) | FastAPI StreamingResponse SSE endpoint, EventSource on frontend |
| INPT-06 | User can upload background music or select from bundled tracks | File upload endpoint + bundled royalty-free tracks in static/music/ |
| SCEN-04 | User can edit scene descriptions and prompts before image generation | Scene editor UI with editable text fields, PATCH endpoint for scene updates |
| ORCH-02 | n8n workflows handle full pipeline | Extend n8n workflow to include TTS and audio mixing stages |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| kokoro-onnx | 0.5.x | Hindi TTS | Lightweight ONNX-based, native Hindi voices, CPU-friendly, no GPU VRAM needed |
| pydub | 0.25.x | Audio mixing/ducking | Simple API for overlay, volume adjustment, export; wraps FFmpeg |
| FFmpeg (libass) | system | Subtitle burning | ASS subtitles render Devanagari correctly unlike drawtext |
| sse-starlette | 2.x | SSE for FastAPI | OR use raw StreamingResponse -- both work, sse-starlette adds event naming |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| soundfile | 0.12.x | WAV read/write | Required by kokoro-onnx for audio output |
| pysubs2 | 1.7.x | ASS subtitle generation | Programmatic creation of ASS files with styling and timing |
| Noto Sans Devanagari | font | Hindi subtitle font | Proper Devanagari glyph rendering |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| kokoro-onnx | Coqui XTTS-v2 | Better voice cloning but needs GPU, poor Hindi out-of-box, requires fine-tuning |
| pydub | FFmpeg CLI directly | More control but much more complex for mixing/ducking logic |
| pysubs2 | Manual ASS string building | pysubs2 handles escaping, styling, timing correctly |

**Installation:**
```bash
pip install kokoro-onnx soundfile pydub pysubs2 sse-starlette
```

Plus download kokoro model files:
- `kokoro-v1.0.onnx` (~82MB)
- `voices-v1.0.bin`

From: https://github.com/thewh1teagle/kokoro-onnx/releases

## Architecture Patterns

### New Services to Add
```
app/
├── services/
│   ├── tts.py              # Hindi TTS via kokoro-onnx
│   ├── audio_mixer.py      # Background music ducking + mixing
│   ├── subtitles.py        # ASS subtitle generation from TTS timestamps
│   └── progress.py         # SSE event broadcaster
├── routes/
│   ├── projects.py         # Extended with scene edit endpoints
│   └── progress.py         # SSE streaming endpoint
├── templates/
│   ├── preview.html        # Scene preview/edit page
│   └── status.html         # Updated with SSE progress
└── static/
    ├── music/              # Bundled royalty-free tracks
    └── fonts/              # Noto Sans Devanagari
```

### Pattern 1: TTS Service
**What:** Wraps kokoro-onnx to generate per-scene Hindi audio
**When to use:** Called after scene planning, before animation (audio duration drives animation duration)

```python
from kokoro_onnx import Kokoro
import soundfile as sf

class TTSService:
    def __init__(self, model_path: str, voices_path: str):
        self.kokoro = Kokoro(model_path, voices_path)

    async def generate_scene_audio(self, text: str, output_path: str, voice: str = "hi_alpha") -> float:
        """Generate audio for scene text. Returns duration in seconds."""
        samples, sr = self.kokoro.create(text, voice=voice, speed=1.0)
        sf.write(output_path, samples, sr)
        return len(samples) / sr
```

### Pattern 2: SSE Progress Broadcasting
**What:** Pipeline stages emit events; SSE endpoint streams them to frontend
**When to use:** Throughout pipeline execution

```python
import asyncio
from typing import AsyncGenerator

class ProgressBroadcaster:
    def __init__(self):
        self._subscribers: dict[str, asyncio.Queue] = {}

    def subscribe(self, project_id: str) -> asyncio.Queue:
        queue = asyncio.Queue()
        self._subscribers.setdefault(project_id, []).append(queue)
        return queue

    async def emit(self, project_id: str, event: dict):
        for queue in self._subscribers.get(project_id, []):
            await queue.put(event)

# SSE endpoint
async def progress_stream(project_id: str) -> AsyncGenerator:
    queue = broadcaster.subscribe(project_id)
    try:
        while True:
            event = await queue.get()
            yield f"data: {json.dumps(event)}\n\n"
            if event.get("status") in ("completed", "failed"):
                break
    except asyncio.CancelledError:
        pass
```

### Pattern 3: ASS Subtitle Generation
**What:** Generate ASS subtitles from TTS word/segment timestamps
**When to use:** After TTS generates audio with timing data

```python
import pysubs2

def create_subtitles(segments: list[dict], font: str = "Noto Sans Devanagari") -> pysubs2.SSAFile:
    subs = pysubs2.SSAFile()
    subs.styles["Default"] = pysubs2.SSAStyle(
        fontname=font, fontsize=48, primarycolor=pysubs2.Color(255, 255, 255),
        outlinecolor=pysubs2.Color(0, 0, 0), outline=2, bold=True
    )
    for seg in segments:
        subs.events.append(pysubs2.SSAEvent(
            start=int(seg["start"] * 1000),
            end=int(seg["end"] * 1000),
            text=seg["text"]
        ))
    return subs
```

### Pattern 4: Audio Ducking
**What:** Lower background music volume during narration, full volume in gaps
**When to use:** Final audio mixing step

```python
from pydub import AudioSegment

def mix_with_ducking(narration_path: str, music_path: str, output_path: str, duck_db: int = -15):
    narration = AudioSegment.from_file(narration_path)
    music = AudioSegment.from_file(music_path)
    # Loop music to match narration length
    if len(music) < len(narration):
        repeats = (len(narration) // len(music)) + 1
        music = music * repeats
    music = music[:len(narration)]
    # Simple approach: duck entire music track (narration plays throughout)
    ducked = music + duck_db
    combined = ducked.overlay(narration)
    combined.export(output_path, format="mp3")
```

### Anti-Patterns to Avoid
- **drawtext for Hindi:** FFmpeg drawtext breaks Devanagari conjuncts/ligatures. Always use ASS + libass.
- **WebSocket for one-way progress:** SSE is simpler and sufficient for server-to-client progress updates.
- **Generating full video audio in one pass:** Generate per-scene audio first, then concatenate. This enables scene-level re-generation.
- **Hardcoded animation duration:** Animation duration must be driven by audio duration, not the other way around.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Hindi TTS | Custom model loading | kokoro-onnx | Handles phoneme conversion, model loading, voice selection |
| Subtitle timing format | Manual ASS string building | pysubs2 | ASS format is complex with style overrides, escaping rules |
| Audio mixing/ducking | Raw FFmpeg filter chains | pydub | Simpler API, handles format conversion, avoids filter_complex syntax |
| SSE protocol formatting | Manual string formatting | sse-starlette or StreamingResponse | Handles event IDs, reconnection, proper formatting |
| Devanagari font rendering | System font detection | Bundle Noto Sans Devanagari | Consistent rendering across environments |

## Common Pitfalls

### Pitfall 1: Devanagari Rendering in FFmpeg
**What goes wrong:** Hindi text appears garbled -- half-letters and conjuncts break apart
**Why it happens:** FFmpeg drawtext does not properly support complex Indic script shaping
**How to avoid:** Use ASS subtitle format with libass filter (`-vf "ass=file.ass"`), never drawtext
**Warning signs:** Characters appearing separately instead of combined (e.g., "क" + "्" + "ष" instead of "क्ष")

### Pitfall 2: Audio-Video Duration Mismatch
**What goes wrong:** Narration cuts off or video has long silence at end
**Why it happens:** Animation duration was set independently of audio duration
**How to avoid:** Generate TTS audio FIRST, measure duration, THEN set animation duration to match
**Warning signs:** Scene audio and video lengths differ by more than 0.5s

### Pitfall 3: GPU VRAM Contention with TTS
**What goes wrong:** OOM errors if TTS model loads while ComfyUI/Ollama are running
**Why it happens:** Multiple GPU models loaded simultaneously
**How to avoid:** kokoro-onnx runs on CPU (ONNX Runtime) so no GPU conflict. If using XTTS-v2, must unload other GPU models first.
**Warning signs:** CUDA OOM errors during TTS generation

### Pitfall 4: SSE Connection Drops
**What goes wrong:** Progress stops updating in browser
**Why it happens:** Proxy timeout, network interruption, browser tab sleep
**How to avoid:** Use EventSource auto-reconnect, include last-event-id, store progress in DB as fallback
**Warning signs:** Frontend shows stale progress, no error displayed

### Pitfall 5: Background Music Licensing
**What goes wrong:** YouTube copyright strikes on uploaded videos
**Why it happens:** Using non-royalty-free music
**How to avoid:** Bundle only CC0/royalty-free tracks, document licenses clearly
**Warning signs:** YouTube Content ID matches

## Code Examples

### FFmpeg ASS Subtitle Burning Command
```bash
# Burn ASS subtitles into video with libass
ffmpeg -y -i input.mp4 -vf "ass=subtitles.ass" -c:v libx264 -c:a copy output.mp4
```

### Pipeline Stage Order Change
Current (Phase 1): scenes -> images -> animation -> compilation
New (Phase 2): scenes -> [USER EDIT] -> images -> TTS -> animation(duration=audio) -> subtitles -> music mixing -> compilation

### SSE Frontend Pattern
```javascript
const evtSource = new EventSource(`/api/projects/${projectId}/progress`);
evtSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    updateProgressUI(data.stage, data.progress, data.message);
};
evtSource.onerror = () => {
    // Auto-reconnects; poll DB status as fallback
    setTimeout(() => fetchStatusFromAPI(projectId), 2000);
};
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Coqui TTS (company dead) | kokoro-onnx / community forks | 2024 | Use kokoro-onnx for new projects |
| SRT subtitles for Hindi | ASS via libass | Ongoing | Only reliable method for Devanagari in FFmpeg |
| WebSocket for progress | SSE (one-way) | Convention | Simpler, auto-reconnect, HTTP-native |

## Open Questions

1. **kokoro-onnx Hindi voice quality**
   - What we know: Hindi voices exist (hi_alpha etc.), model is 82M params
   - What's unclear: Actual quality for long-form Hindi narration, naturalness
   - Recommendation: Test early in implementation; XTTS-v2 (with fine-tuning) is fallback

2. **kokoro-onnx word-level timestamps**
   - What we know: kokoro-onnx returns audio samples
   - What's unclear: Whether it provides per-word timing for subtitle sync
   - Recommendation: May need to use a separate forced alignment tool (e.g., whisper for alignment) or sentence-level subtitles

3. **n8n workflow extension (ORCH-02)**
   - What we know: n8n orchestrates pipeline already
   - What's unclear: How to add TTS and audio mixing as n8n nodes
   - Recommendation: Use n8n HTTP Request nodes calling FastAPI endpoints for each new stage

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest + pytest-asyncio |
| Config file | None (uses defaults from requirements.txt) |
| Quick run command | `pytest tests/ -x -q` |
| Full suite command | `pytest tests/ -v` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| AUDIO-01 | TTS generates Hindi WAV from text | unit | `pytest tests/test_tts.py -x` | No - Wave 0 |
| AUDIO-02 | Per-scene audio duration matches animation | integration | `pytest tests/test_audio_sync.py -x` | No - Wave 0 |
| AUDIO-03 | Music ducking lowers volume during speech | unit | `pytest tests/test_audio_mixer.py -x` | No - Wave 0 |
| AUDIO-04 | ASS subtitles generated with correct timing | unit | `pytest tests/test_subtitles.py -x` | No - Wave 0 |
| INPT-04 | Scene preview and re-generation | integration | `pytest tests/test_scene_edit.py -x` | No - Wave 0 |
| INPT-05 | SSE events stream during pipeline | integration | `pytest tests/test_progress.py -x` | No - Wave 0 |
| INPT-06 | Music upload and selection | unit | `pytest tests/test_music_upload.py -x` | No - Wave 0 |
| SCEN-04 | Scene description/prompt editing | unit | `pytest tests/test_scene_edit.py -x` | No - Wave 0 |
| ORCH-02 | Extended pipeline includes TTS+audio stages | integration | `pytest tests/test_pipeline_v2.py -x` | No - Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/ -x -q`
- **Per wave merge:** `pytest tests/ -v`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_tts.py` -- covers AUDIO-01 (mock kokoro-onnx, verify WAV output)
- [ ] `tests/test_audio_mixer.py` -- covers AUDIO-03 (verify ducking logic)
- [ ] `tests/test_subtitles.py` -- covers AUDIO-04 (verify ASS file generation)
- [ ] `tests/test_audio_sync.py` -- covers AUDIO-02 (duration matching)
- [ ] `tests/test_progress.py` -- covers INPT-05 (SSE event streaming)
- [ ] `tests/test_scene_edit.py` -- covers INPT-04, SCEN-04 (edit and regenerate)
- [ ] `tests/test_music_upload.py` -- covers INPT-06
- [ ] `tests/test_pipeline_v2.py` -- covers ORCH-02 (extended pipeline)

## Sources

### Primary (HIGH confidence)
- [kokoro-onnx PyPI](https://pypi.org/project/kokoro-onnx/) -- v0.5.0, Hindi voice support confirmed
- [kokoro-onnx GitHub](https://github.com/thewh1teagle/kokoro-onnx) -- model download, API examples
- [FFmpeg HowToBurnSubtitlesIntoVideo](https://trac.ffmpeg.org/wiki/HowToBurnSubtitlesIntoVideo) -- official FFmpeg wiki

### Secondary (MEDIUM confidence)
- [StackOverflow Hindi FFmpeg](https://superuser.com/questions/1833023/how-to-correct-hindi-text-rendering-when-using-ffmpeg) -- Devanagari rendering issues confirmed by multiple users
- [FastAPI SSE patterns](https://medium.com/@mikez.garcia/how-to-push-data-to-the-browser-with-fastapi-and-python-using-server-sent-events-f4bc862df42a) -- StreamingResponse SSE pattern
- [pydub audio mixing](https://blog.devops.dev/creating-dynamic-audio-narratives-a-guide-to-combining-text-to-speech-and-music-using-python-d465c6caa83d) -- TTS + music overlay pattern

### Tertiary (LOW confidence)
- kokoro-onnx Hindi voice quality for long narration -- needs validation
- kokoro-onnx word-level timestamp support -- needs validation

## Metadata

**Confidence breakdown:**
- Standard stack: MEDIUM - kokoro-onnx Hindi is confirmed available but quality untested for long-form
- Architecture: HIGH - patterns are well-established (SSE, pydub, ASS subtitles)
- Pitfalls: HIGH - Devanagari rendering issues well-documented by community

**Research date:** 2026-03-10
**Valid until:** 2026-04-10 (30 days -- stack is relatively stable)
