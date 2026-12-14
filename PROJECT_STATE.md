# Project State

## Current stage

Step 0 complete. Approved translation and text fixtures are frozen. Step 1
baseline remains incomplete pending labeled voice fixtures, TTS/interruption
test capability, and scoring. Step 2 audit is read-only and complete; no
cleanup or optimization has been performed.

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

- No `/bench/baseline.json` existed at inspection time; it remains uncreated
  because required voice inputs and the TTS test path are missing.
- User-approved frozen text fixtures are in `bench/data/translation.jsonl`
  (61 cases: 31 EN→AR, 30 AR→EN, 15 Egyptian Arabic, 3 mixed-language) and
  `bench/data/text.jsonl` (20 prompts with references). `bench/data/manifest.json`
  records SHA-256 checksums. JSON structure, counts, checksums, both translation
  directions, and Egyptian case count were validated locally.
- No quality or latency scores have been collected; the frozen inputs have not
  been evaluated.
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
- Frozen text fixture checkpoint: `638d8d1`
- Tag before the next state update: `pre-step-1-final-state-update`
- Local data, recordings, model weights, Python caches, and `.venv` were excluded.

## Open issues

- Review and freeze benchmark references before scoring.
- Obtain labeled English/Arabic/Egyptian STT clips; the existing six recordings
  have no references or labels.
- Add or provide a TTS implementation before interruption and first-audio tests.
- Chat model size and idle application resource use are not measured.
- No optimization has been tested against the quality/speed gates.

## Next 3 actions

1. Provide ten labeled English/Arabic voice clips and select how the five
   interruption cases will be tested.
2. Provide or approve an existing local TTS implementation for the requested
   audio-latency and interruption measurements.
3. Define the chat/grammar prompt scoring rubric, then measure and save the
   complete baseline before considering any optimization.
