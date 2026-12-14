import gc
import time
from dataclasses import dataclass

import ctranslate2
import sentencepiece as spm

from app.config import settings
from app.core.base_engine import BaseEngine
from app.core.glossary import Glossary, Slot
from app.core.languages import nllb_code
from app.core.text_utils import detect_language, split_lines
from app.core.translation_context import Pair, TranslationContext

_SPECIAL_TOKENS = {"</s>", "<s>", "<pad>", "<unk>"}
_SPM_FILE = "sentencepiece.bpe.model"


@dataclass
class TranslationResult:
    text: str
    src: str
    tgt: str
    glossary_hits: int
    glossary_fallbacks: int
    seconds: float


class TranslationEngine(BaseEngine):
    name = "translation"
    estimated_ram_gb = settings.translation_ram_gb

    def __init__(self, glossary: Glossary | None = None, context: TranslationContext | None = None) -> None:
        super().__init__()
        self.glossary = glossary if glossary is not None else Glossary(settings.glossary_path)
        self.context = context if context is not None else TranslationContext(
            settings.context_path, settings.context_max_pairs
        )
        self._translator: ctranslate2.Translator | None = None
        self._sp: spm.SentencePieceProcessor | None = None

    def load(self) -> None:
        model_dir = settings.translation_model_dir
        sp_path = model_dir / _SPM_FILE
        if not (model_dir / "model.bin").exists() or not sp_path.exists():
            raise RuntimeError("Translation model not found. Run: python -m scripts.download_translation_model")
        self._translator = ctranslate2.Translator(
            str(model_dir),
            device="cpu",
            compute_type="int8",
            intra_threads=settings.translation_threads,
        )
        self._sp = spm.SentencePieceProcessor(model_file=str(sp_path))
        self._loaded = True

    def unload(self) -> None:
        self._translator = None
        self._sp = None
        self._loaded = False
        gc.collect()

    def resolve_direction(self, text: str, src: str | None, tgt: str | None, dialect: bool) -> tuple[str, str]:
        if src is None:
            src = detect_language(text)
        if src is None:
            last = self.context.last_direction()
            src = last[0] if last else "en"
        if tgt is None:
            if src == "en":
                tgt = "arz" if dialect else "ar"
            else:
                tgt = "en"
        if src == tgt:
            raise ValueError("Source and target languages are identical")
        return src, tgt

    def translate(
        self,
        text: str,
        src: str | None = None,
        tgt: str | None = None,
        dialect: bool = False,
        use_glossary: bool = True,
    ) -> TranslationResult:
        if not self._loaded:
            raise RuntimeError("Translation engine is not loaded")
        started = time.perf_counter()
        src, tgt = self.resolve_direction(text, src, tgt, dialect)
        lines = split_lines(text)
        sentences = [s for line in lines for s in line]
        if not sentences:
            return TranslationResult("", src, tgt, 0, 0, 0.0)

        outputs, hits, fallbacks = self._translate_sentences(sentences, src, tgt, use_glossary)

        rebuilt: list[str] = []
        position = 0
        for line in lines:
            rebuilt.append(" ".join(outputs[position:position + len(line)]))
            position += len(line)
        result_text = "\n".join(rebuilt)

        self.context.add(Pair(src, tgt, text.strip(), result_text))
        return TranslationResult(result_text, src, tgt, hits, fallbacks, time.perf_counter() - started)

    def _translate_sentences(
        self, sentences: list[str], src: str, tgt: str, use_glossary: bool
    ) -> tuple[list[str], int, int]:
        masked: list[str] = []
        slot_lists: list[list[Slot]] = []
        for sentence in sentences:
            if use_glossary:
                text, slots = self.glossary.mask(sentence, src, tgt)
            else:
                text, slots = sentence, []
            masked.append(text)
            slot_lists.append(slots)

        raw = self._run(masked, src, tgt)

        outputs: list[str] = []
        retry: list[int] = []
        hits = 0
        for index, (text, slots) in enumerate(zip(raw, slot_lists)):
            restored, complete = self.glossary.restore(text, slots, tgt)
            outputs.append(restored)
            if slots and complete:
                hits += len(slots)
            elif slots:
                retry.append(index)

        fallbacks = 0
        if retry:
            plain = self._run([sentences[i] for i in retry], src, tgt)
            for index, text in zip(retry, plain):
                outputs[index] = text
                slots = slot_lists[index]
                if all(slot.term in text for slot in slots):
                    hits += len(slots)
                else:
                    fallbacks += 1
        return outputs, hits, fallbacks

    def _run(self, sentences: list[str], src: str, tgt: str) -> list[str]:
        src_code = nllb_code(src)
        tgt_code = nllb_code(tgt)
        batch = [[src_code, *self._sp.encode(s, out_type=str), "</s>"] for s in sentences]
        results = self._translator.translate_batch(
            batch,
            target_prefix=[[tgt_code]] * len(batch),
            beam_size=settings.translation_beam_size,
            max_decoding_length=settings.translation_max_length,
            max_batch_size=16,
        )
        outputs: list[str] = []
        for result in results:
            tokens = [t for t in result.hypotheses[0][1:] if t not in _SPECIAL_TOKENS]
            outputs.append("".join(tokens).replace("▁", " ").strip())
        return outputs
