# Project State

## Current stage

Step 0 complete. Step 1 is blocked pending review/freezing of the text drafts,
labeled voice fixtures, and TTS/interruption test capability. Step 2 audit is
read-only and complete; no cleanup or optimization has been performed.

## Environment profile

| Item | Measured value |
|---|---|
| CPU | Intel Core i5-1145G7, 4 cores / 8 logical processors |
| RAM | 15.73 GiB total; 5.52 GiB free when profiled |
| GPU | Intel Iris Xe integrated graphics; 2 GiB reported adapter memory is shared, not dedicated VRAM |
| Disk | C: 140.94 GiB free |
| OS | Windows 11 Pro, build 26300 (10.0.26300) |
| Python | 3.11.9 |
| CPU features | AVX2, AVX-512F, AVX-512CD and AVX-512SKX detected; AVX-512 VNNI not detected |

## Format and quantization targets

- Keep translation and STT on CPU with the existing CTranslate2 INT8 models as
  the measured reference candidates; they occupy 600.83 MiB and 141.03 MiB,
  respectively. No smaller model is selected until it passes the quality gates.
- The integrated GPU has no dedicated VRAM; do not assume CUDA or GPU offload.
  Any other backend/offload requires a measured compatibility and performance
  check first.
- The current chat model is configured through Ollama as `qwen2.5:0.5b`; its
  local disk footprint was not measured. Any GGUF quantization comparison is
  deferred until a repeatable chat quality and latency baseline exists.
- No TTS model/runtime is present in the project inventory; no TTS format or
  quantization target is selected.

## Baseline and benchmark history

- No `/bench/data` or `/bench/baseline.json` existed at inspection time.
- Review-only drafts now exist at `bench/draft_translation.jsonl` and
  `bench/draft_text.jsonl`: 61 valid translation cases (31 EN→AR, 30 AR→EN,
  15 Egyptian Arabic, 3 mixed-language) and 20 prompts with reference answers.
  Structure and counts validated locally. These are drafts, not frozen or
  scored benchmark inputs.
- Available voice data: six mono, 16 kHz WAV recordings (one 4.00 s mic test and
  five 1.76–2.62 s utterances); reference transcripts and noise/language labels
  were not present.
- No fixed 50+ translation reference pairs, 20 chat/grammar reference prompts,
  or five reproducible interruption cases were present.
- No TTS implementation exists, so time-to-first-audio and interruption latency
  cannot currently be measured.
- A prior post-STT-change test run reported 81 passed and 2 skipped; this is not
  a pre-change quality baseline.
- Benchmark scores and before/after deltas: not measured. No benchmark was
  scored in this stage.

## Read-only size and audit findings

| Item | Size | Evidence / status |
|---|---:|---|
| Translation model directory | 600.83 MiB | Existing `nllb-600m-ct2-int8` CTranslate2 model |
| STT model directory | 141.03 MiB | Existing `whisper-base` model |
| Virtual environment | 0.352 GiB | 7,009 files; excluded from Git checkpoint |
| Hugging Face model cache metadata | 0.004 MiB | Present under both model directories |
| Python bytecode caches | 0.401 MiB | 62 files outside the virtual environment |
| pytest cache | 0.006 MiB | Five files |
| Exact duplicate content | None among model weights | Repeated empty package initializers and repeated Hugging Face metadata are not evidence of removable assets |
| Unused declared requirements | No obvious misses | Static import-name scan only; not a full dependency analysis |

No files were deleted. Cache and data removal candidates require separate
approval and a checkpoint.

## Checkpoint

- Git initialized after explicit authorization.
- Source/config/tests-only initial checkpoint: `2ffd68d`
- Tag: `pre-step-0-environment-profile`
- Fixture-draft checkpoint: `325a36e`
- Tag before the next state update: `pre-step-1-state-update`
- Local data, recordings, model weights, Python caches, and `.venv` were excluded.

## Open issues

- Review and freeze benchmark references before scoring.
- Obtain labeled English/Arabic/Egyptian STT clips; the existing six recordings
  have no references or labels.
- Add or provide a TTS implementation before interruption and first-audio tests.
- Chat model size and idle application resource use are not measured.
- No optimization has been tested against the quality/speed gates.

## Next 3 actions

1. Review the translation and text drafts; revise as needed, then explicitly
   approve before freezing or scoring.
2. Provide labeled voice fixtures and decide how TTS interruption tests will
   be run.
3. After all fixtures are approved and complete, establish and save the full
   baseline before considering any optimization.
