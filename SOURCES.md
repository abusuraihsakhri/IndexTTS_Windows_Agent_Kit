# Official verification sources (checked 2026-12-02)
- https://github.com/index-tts/index-tts/blob/main/README.md — uv install, checkpoint commands, Python API, emotion modes.
- https://github.com/index-tts/index-tts/blob/main/webui.py — launch flags and automatic low-VRAM behavior.
- https://github.com/index-tts/index-tts/blob/main/indextts/infer_v2_5.py — constructor, inference signatures and low-memory splitting.
- https://github.com/index-tts/index-tts/blob/main/pyproject.toml — dependency and extras definitions.
- https://huggingface.co/IndexTeam/IndexTTS-2.5 — model card, approximate 6 GB inference VRAM.
- https://huggingface.co/IndexTeam/IndexTTS-2.5/tree/main — primary checkpoint size.
- https://huggingface.co/IndexTeam/IndexTTS-2.5/blob/main/LICENSE — review before commercial usage.
- https://docs.astral.sh/uv/ — package manager.

Upstream main may change. Record exact versions during installation. Suggested presets, disk allowance and segment settings are local design choices, not official benchmarks. The authoring environment has no access to the target Windows GPU; tests must be executed by the local agent.
