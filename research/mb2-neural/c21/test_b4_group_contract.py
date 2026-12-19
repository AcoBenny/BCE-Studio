"""C21B4 exact 4:2 grouped and 4:4 ungrouped attention witness.

No model files, conversion, real inference, or KQ diagnostic. The real C15/C17
graph and tile paths read a tiny in-memory F32 bank; only custody/metadata are
test doubles. Expected mapping is fixed, not inferred from the decoder.
"""
import math
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] /
                        "bce-executable-memory/BCE-FCR015"))
import llama_decoder as ld
import adaptive_decoder as ad

D, H, HD, C = 8, 4, 2, 8
EPS, BASE = 1e-5, 10000.
LIMIT = 2e-5


def bank(kv):
    emb = np.array([[1, 2, 3, 4, -1, -2, -3, -4],
                    [2, -1, 1, 3, -2, 1, -1, -3],
                    [1, 1, 1, 1, 1, 1, 1, 1],
                    [-1, 2, -3, 4, -1, 2, -3, 4],
                    [2, 1, 4, 3, -2, -1, -4, -3]], dtype=np.float32)
    eye = np.eye(D, dtype=np.float32)
    # Opposite V for the two groups; four distinct V pairs for MHA.
    v = np.stack([eye[0], eye[1], -eye[0], -eye[1],
                  eye[2], eye[3], -eye[2], -eye[3]])[:kv*HD]
    prefix = "blk.0."
    return {
        "token_embd.weight": emb, "output_norm.weight": np.ones(D, np.float32),
        prefix+"attn_norm.weight": np.ones(D, np.float32),
        prefix+"ffn_norm.weight": np.ones(D, np.float32),
        prefix+"attn_q.weight": eye,
        prefix+"attn_k.weight": eye[:kv*HD].copy(),
        prefix+"attn_v.weight": v,
        prefix+"attn_output.weight": eye,
        prefix+"ffn_gate.weight": np.zeros_like(eye),
        prefix+"ffn_up.weight": np.zeros_like(eye),
        prefix+"ffn_down.weight": np.zeros_like(eye),
    }


def metadata(kv):
    m = {"embedding_length": D, "attention.head_count": H,
         "attention.head_count_kv": kv, "feed_forward_length": D,
         "block_count": 1, "context_length": C, "rope.dimension_count": HD,
         "attention.layer_norm_rms_epsilon": EPS, "rope.freq_base": BASE}
    out = {"llama."+k: v for k, v in m.items()}
    out.update({"tokenizer.ggml."+k: v for k, v in {
        "model": "llama", "tokens": ["<unk>", "<s>", "</s>", "▁", "a"],
        "scores": [-10., -10., -10., 0., 0.],
        "token_type": [2, 3, 3, 1, 1], "bos_token_id": 1,
        "eos_token_id": 2, "unknown_token_id": 0, "add_bos_token": True,
        "add_eos_token": False}.items()})
    return out


class MemoryReader:
    def __init__(self, weights):
        self.raw = {k: v.astype("<f4").tobytes() for k, v in weights.items()}
        self.index = {k: dict(dimensions=tuple(reversed(v.shape)), type_id=0,
                              bytes=v.nbytes, elements=v.size)
                      for k, v in weights.items()}
        self.manifest = {"ir": {"format": "GGUF", "architecture": "llama"}}
        self.open = False

    def __enter__(self):
        self.open = True
        return self

    def __exit__(self, *args):
        self.open = False

    def check(self):
        if not self.open:
            raise AssertionError("closed bank")

    def read(self, name, offset, size):
        self.check()
        data = self.raw[name][offset:offset+size]
        if len(data) != size:
            raise AssertionError("out-of-range read")
        return data


def expected(weights, ids, mapping):
    """Separate scalar full-prefix reference, no runtime KV or decoder helpers."""
    def dot(a, b):
        return math.fsum(float(x)*float(y) for x, y in zip(a, b))

    def norm(x):
        scale = math.sqrt(dot(x, x)/D + EPS)
        return [float(v)/scale for v in x]

    def project(matrix, x):
        return [dot(row, x) for row in matrix]

    def rotate(x, t):
        a, b = x
        return [a*math.cos(t)-b*math.sin(t), a*math.sin(t)+b*math.cos(t)]

    prefix = "blk.0."
    z = [norm(weights["token_embd.weight"][i]) for i in ids]
    q = [project(weights[prefix+"attn_q.weight"], x) for x in z]
    k = [project(weights[prefix+"attn_k.weight"], x) for x in z]
    v = [project(weights[prefix+"attn_v.weight"], x) for x in z]
    answers = []
    for t, token in enumerate(ids):
        heads = []
        for h, g in enumerate(mapping):
            query = rotate(q[t][2*h:2*h+2], t)
            scores = [dot(query, rotate(k[j][2*g:2*g+2], j))/math.sqrt(HD)
                      for j in range(t+1)]
            exps = [math.exp(s-max(scores)) for s in scores]
            denom = math.fsum(exps)
            heads.extend(math.fsum(exps[j]/denom*v[j][2*g+i]
                                   for j in range(t+1)) for i in range(HD))
        residual = [float(a)+b for a, b in zip(weights["token_embd.weight"][token], heads)]
        logits = project(weights["token_embd.weight"], norm(residual))
        answers.append((np.array(heads), np.array(logits)))
    return answers


class GroupContract(unittest.TestCase):
    def witness(self, kv, mapping, wrong):
        weights = bank(kv)
        ids = [1, 3]
        oracle = expected(weights, ids, mapping)
        wrong_oracle = expected(weights, ids, wrong)
        # Discriminating witness fixed before running either route.
        for (a, _), (b, _) in zip(oracle, wrong_oracle):
            self.assertGreater(float(np.max(abs(a-b))), LIMIT)
        for route in ("C15", "C17"):
            with self.subTest(route=route):
                reader = MemoryReader(weights)
                with patch.object(ld.bc, "BrainReader", return_value=reader), \
                     patch.object(ld, "metadata", return_value=metadata(kv)):
                    decoder = (ld.Decoder(None, None) if route == "C15" else
                               ad.AdaptiveDecoder(None, None, prompt="a", limit=2))
                    with decoder as actual:
                        self.assertEqual(actual.output, "token_embd.weight")
                        for pos, token in enumerate(ids):
                            records = {}
                            domains = []
                            def sink(p, layer, name, val):
                                if name == "attention_domain":
                                    domains.append(val)
                                elif name == "kqv_out":
                                    records[name] = val
                            logits = actual.step(token, stage_sink=sink)
                            expected_heads, expected_logits = oracle[pos]
                            self.assertLess(float(np.max(abs(records["kqv_out"]-expected_heads))), LIMIT)
                            self.assertLess(float(np.max(abs(logits-expected_logits))), LIMIT)
                            self.assertEqual([x["kv_head"] for x in domains], list(mapping))
                            self.assertEqual([x["head"] for x in domains], list(range(H)))
                            self.assertTrue(all(x["logical_keys"] == list(range(pos+1)) for x in domains))
                            self.assertGreater(float(np.max(abs(records["kqv_out"]-wrong_oracle[pos][0]))), LIMIT)
                        self.assertEqual(actual.position, len(ids))
                    self.assertIsNone(decoder.k)
                    self.assertIsNone(decoder.v)
                    self.assertFalse(reader.open)

    def test_grouped_four_queries_two_groups(self):
        self.witness(2, (0, 0, 1, 1), (1, 1, 0, 0))

    def test_ungrouped_four_queries_four_groups(self):
        self.witness(4, (0, 1, 2, 3), (1, 0, 3, 2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
