import logging
import re
from threading import RLock
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from src.whosabi_search.config import settings
from src.whosabi_search.schemas import ProviderIn, Filters

logger = logging.getLogger(__name__)

def _normalise(value: str | None) -> str:
    return re.sub(r"\s+", " ", (value or "").lower()).strip()

class SearchEngine:
    def __init__(self):
        self._lock = RLock()
        self._providers: dict[str, ProviderIn] = {}
        self._model = None
        self._embeddings = None
        self._tfidf = None
        self._tfidf_matrix = None

    @property
    def count(self) -> int:
        return len(self._providers)

    def _get_model(self):
        if self._model is None:
            logger.info("Loading embedding model: %s", settings.model_name)
            self._model = SentenceTransformer(settings.model_name)
        return self._model

    @staticmethod
    def _document(provider: ProviderIn) -> str:
        return " ".join([
            provider.display_name, provider.provider_type, provider.profession,
            " ".join(provider.services), " ".join(provider.skills),
            provider.description, provider.location or "", " ".join(provider.service_areas)
        ])

    def _rebuild(self):
        records = list(self._providers.values())
        if not records:
            self._embeddings = None
            self._tfidf = None
            self._tfidf_matrix = None
            return
        docs = [self._document(p) for p in records]
        self._embeddings = self._get_model().encode(
            docs, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False
        )
        self._tfidf = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
        self._tfidf_matrix = self._tfidf.fit_transform(docs)

    def sync(self, providers: list[ProviderIn]) -> int:
        new_records = {p.id: p for p in providers if p.profile_status == "active"}
        with self._lock:
            self._providers = new_records
            self._rebuild()
        return len(self._providers)

    def upsert(self, provider: ProviderIn) -> int:
        with self._lock:
            if provider.profile_status == "active":
                self._providers[provider.id] = provider
            else:
                self._providers.pop(provider.id, None)
            self._rebuild()
            return len(self._providers)

    def delete(self, provider_id: str) -> bool:
        with self._lock:
            existed = self._providers.pop(provider_id, None) is not None
            self._rebuild()
            return existed

    def search(self, query: str, filters: Filters | None, top_k: int):
        with self._lock:
            providers = list(self._providers.values())
            if not providers:
                return []
            docs = [self._document(p) for p in providers]
            query_embedding = self._get_model().encode(
                [query], convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=False
            )
            semantic = cosine_similarity(query_embedding, self._embeddings)[0]
            lexical_query = self._tfidf.transform([query])
            lexical = cosine_similarity(lexical_query, self._tfidf_matrix)[0]
            total_weight = settings.semantic_weight + settings.lexical_weight
            scores = (settings.semantic_weight * semantic + settings.lexical_weight * lexical) / total_weight
            terms = set(re.findall(r"[a-z0-9]+", _normalise(query)))
            ranked = []
            for i, provider in enumerate(providers):
                if provider.profile_status != "active":
                    continue
                if filters:
                    if filters.provider_type and provider.provider_type != filters.provider_type:
                        continue
                    if filters.profession and _normalise(filters.profession) not in _normalise(provider.profession):
                        continue
                    if filters.service and not any(_normalise(filters.service) in _normalise(s) for s in provider.services):
                        continue
                    if filters.location:
                        place_text = _normalise(" ".join([provider.location or "", *provider.service_areas]))
                        if _normalise(filters.location) not in place_text:
                            continue
                    if filters.max_budget is not None and provider.min_price is not None and provider.min_price > filters.max_budget:
                        continue
                    if filters.min_rating is not None and (provider.rating is None or provider.rating < filters.min_rating):
                        continue
                    if filters.available_only and provider.is_available is not True:
                        continue
                    if filters.verified_only and provider.is_verified is not True:
                        continue
                haystack = _normalise(docs[i])
                reasons = ["semantic_match"] if semantic[i] >= 0.25 else []
                if any(_normalise(s) in _normalise(query) or _normalise(query) in _normalise(s) for s in provider.services):
                    reasons.append("service_match")
                if filters and filters.location and _normalise(filters.location) in _normalise(" ".join([provider.location or "", *provider.service_areas])):
                    reasons.append("location_match")
                if not reasons and terms.intersection(set(re.findall(r"[a-z0-9]+", haystack))):
                    reasons.append("lexical_match")
                ranked.append((float(scores[i]), provider, reasons or ["relevance_match"]))
            ranked.sort(key=lambda item: item[0], reverse=True)
            return [
                {
                    "provider_id": p.id, "display_name": p.display_name,
                    "provider_type": p.provider_type, "profession": p.profession,
                    "services": p.services, "location": p.location,
                    "rating": p.rating, "review_count": p.review_count,
                    "is_available": p.is_available, "is_verified": p.is_verified,
                    "score": round(max(0.0, min(1.0, score)), 4),
                    "match_reasons": reasons
                }
                for score, p, reasons in ranked[:top_k]
            ]
