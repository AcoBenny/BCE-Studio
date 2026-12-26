"""AR09d.3 inert Gemma4 E2B reference-layout and scalar-operator prototype.

No GGUF parser, runtime registration, ModelPlan, allocation, rights grant,
conversion, generation or activation. Reference fields are not a local header.
"""
from dataclasses import asdict, dataclass
import hashlib
import json
import math

SCHEMA = "BCE-GEMMA4-E2B-LAYOUT-1"
UPSTREAM_REFERENCE = "f477f795cb071baf5b8af6488378366a72034ac4"
EXPECTED_SOURCE_SHA256 = "8e30dff3ac4c8434c49a7036fa15564bdbb6044e42bf04550bf1a096ad7e6a52"


@dataclass(frozen=True)
class ReferenceLayout:
    layers: int
    context: int
    embedding: int
    query_heads: int
    kv_heads: int
    local_head_dim: int
    global_head_dim: int
    window: int
    shared_tail: int
    per_layer_embedding: int
    vocab: int
    local_attention: tuple[bool, ...]

    def __post_init__(self):
        values = (
            self.layers, self.context, self.embedding, self.query_heads,
            self.kv_heads, self.local_head_dim, self.global_head_dim,
            self.window, self.shared_tail, self.per_layer_embedding, self.vocab,
        )
        expected = (35, 131072, 1536, 8, 1, 256, 512, 512, 20, 256, 262144)
        pattern = tuple(i % 5 != 4 for i in range(expected[0]))
        if (any(type(v) is not int for v in values) or values != expected
                or type(self.local_attention) is not tuple
                or any(type(v) is not bool for v in self.local_attention)
                or self.local_attention != pattern):
            raise ValueError("UNSUPPORTED_REFERENCE_LAYOUT")

    @property
    def layout_id(self) -> str:
        # Distinct research identity, deliberately never a legacy plan ID.
        identity = {"schema": SCHEMA, "reference": UPSTREAM_REFERENCE,
                    "source_candidate": EXPECTED_SOURCE_SHA256,
                    "layout": asdict(self)}
        raw = json.dumps(identity, sort_keys=True, separators=(",", ":"), allow_nan=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def kv_owner(self, layer: int) -> int:
        """Reference mapping; shared layers read the last own-KV layer of their type."""
        if type(layer) is not int or not 0 <= layer < self.layers:
            raise ValueError("INVALID_LAYER")
        owned = self.layers - self.shared_tail
        if layer < owned:
            return layer
        # Derive from the checked pattern, not from an unchecked numeric offset.
        return next(i for i in range(owned - 1, -1, -1)
                    if self.local_attention[i] is self.local_attention[layer])

    def fp32_kv_payload_bytes(self, horizon: int) -> int:
        """Ideal logical K+V bytes, no allocator/cache overhead or admission."""
        if type(horizon) is not int or not 1 <= horizon <= self.context:
            raise ValueError("INVALID_HORIZON")
        payload = 0
        for layer in range(self.layers - self.shared_tail):
            local = self.local_attention[layer]
            positions = min(horizon, self.window) if local else horizon
            dim = self.local_head_dim if local else self.global_head_dim
            payload += 2 * positions * self.kv_heads * dim * 4
        return payload


# This instance is a pinned upstream expectation, not an observed GGUF header.
REFERENCE = ReferenceLayout(35, 131072, 1536, 8, 1, 256, 512, 512, 20, 256,
                            262144, tuple(i % 5 != 4 for i in range(35)))


def final_logit_softcap_reference(value: float) -> float:
    """Scalar mathematical reference for the confirmed 30.0 final-logit cap.

    Python double precision for microfixtures only, not qualified FP32 execution.
    """
    if type(value) not in (int, float):
        raise ValueError("INVALID_LOGIT")
    try:
        number = float(value)
    except (OverflowError, ValueError):
        raise ValueError("INVALID_LOGIT") from None
    if not math.isfinite(number):
        raise ValueError("INVALID_LOGIT")
    return 30.0 * math.tanh(number / 30.0)
