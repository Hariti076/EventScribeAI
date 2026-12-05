import hashlib
import logging
import re
from typing import Sequence

import numpy as np

from ..config import settings

logger = logging.getLogger(__name__)


class LazyEmbedder:
    """Lazy-loaded sentence-transformers embedder with deterministic fallback for offline environments."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.embedding_model
        self._model = None
        self._mode = "uninitialized"
        self.dimension = 384

    def _get_dim(self, model) -> int:
        fn = getattr(model, "get_embedding_dimension", None) or getattr(model, "get_sentence_embedding_dimension", None)
        return int((fn() if fn else None) or 384)

    def _load(self) -> None:
        if self._mode != "uninitialized":
            return
        try:
            import socket
            from sentence_transformers import SentenceTransformer

            try:
                self._model = SentenceTransformer(self.model_name, local_files_only=True)
                self._mode = f"sentence-transformers:{self.model_name}"
                self.dimension = self._get_dim(self._model)
                return
            except Exception:
                pass

            # Quick reachability check so offline environments don't wait 2+ minutes on HF retries
            online = False
            try:
                with socket.create_connection(("huggingface.co", 443), timeout=1.5):
                    online = True
            except OSError:
                online = False

            if online:
                try:
                    self._model = SentenceTransformer(self.model_name)
                    self._mode = f"sentence-transformers:{self.model_name}"
                    self.dimension = self._get_dim(self._model)
                    return
                except Exception as exc:
                    logger.warning("Could not load %s (%s); checking cached fallback.", self.model_name, exc)

            try:
                self._model = SentenceTransformer(
                    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
                    local_files_only=True,
                )
                self._mode = "sentence-transformers:paraphrase-multilingual-MiniLM-L12-v2 (cached)"
                self.dimension = self._get_dim(self._model)
                return
            except Exception:
                pass
        except Exception as exc:
            logger.warning("SentenceTransformer unavailable: %s", exc)

        self._mode = "deterministic-hash-384"
        self.dimension = 384

    @property
    def mode(self) -> str:
        self._load()
        return self._mode

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        self._load()
        if not texts:
            return np.zeros((0, self.dimension), dtype=np.float32)

        if self._model is not None:
            vecs = self._model.encode(list(texts), normalize_embeddings=True, show_progress_bar=False)
            return np.asarray(vecs, dtype=np.float32)

        # Deterministic normalized token-hash fallback (offline-safe)
        mat = np.zeros((len(texts), self.dimension), dtype=np.float32)
        for row_idx, text in enumerate(texts):
            tokens = re.findall(r"[a-z0-9]{2,}", text.lower())
            for tok in tokens:
                digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
                bucket = int.from_bytes(digest[:4], "little") % self.dimension
                sign = 1.0 if (digest[4] % 2 == 0) else -1.0
                mat[row_idx, bucket] += sign
            norm = np.linalg.norm(mat[row_idx])
            if norm > 0:
                mat[row_idx] /= norm
        return mat


embedder = LazyEmbedder()
