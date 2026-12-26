"""AR09d.3 bounded mathematical microfixtures, not model qualification."""
from dataclasses import FrozenInstanceError, replace
import math
import unittest

from gemma4_layout import REFERENCE, ReferenceLayout, final_logit_softcap_reference


class Gemma4LayoutTests(unittest.TestCase):
    def test_reference_identity_immutable(self):
        self.assertRegex(REFERENCE.layout_id, r"^[0-9a-f]{64}$")
        self.assertEqual(REFERENCE.layout_id, replace(REFERENCE).layout_id)
        with self.assertRaises(FrozenInstanceError):
            REFERENCE.layers = 1

    def test_own_kv_layers(self):
        self.assertEqual([REFERENCE.kv_owner(i) for i in range(15)], list(range(15)))
        self.assertEqual(sum(REFERENCE.local_attention[:15]), 12)

    def test_shared_tail_reads_by_attention_kind(self):
        for i in range(15, 35):
            self.assertEqual(REFERENCE.kv_owner(i), 13 if i % 5 != 4 else 14)
        self.assertEqual(REFERENCE.kv_owner(34), 14)

    def test_window_and_global_payload(self):
        self.assertEqual(REFERENCE.fp32_kv_payload_bytes(1), 36864)
        self.assertEqual(REFERENCE.fp32_kv_payload_bytes(512), 18874368)
        self.assertEqual(REFERENCE.fp32_kv_payload_bytes(513), 18886656)
        self.assertEqual(REFERENCE.fp32_kv_payload_bytes(131072), 1623195648)

    def test_reject_other_geometry(self):
        for kw in ({"layers": 42}, {"kv_heads": True}, {"global_head_dim": 256},
                   {"shared_tail": 0}, {"local_attention": (True,) * 35},
                   {"local_attention": tuple(int(x) for x in REFERENCE.local_attention)}):
            with self.subTest(kw=kw), self.assertRaisesRegex(ValueError, "UNSUPPORTED_REFERENCE_LAYOUT"):
                replace(REFERENCE, **kw)

    def test_reject_invalid_layer_horizon(self):
        for layer in (-1, 35, True, 1.0, None):
            with self.assertRaisesRegex(ValueError, "INVALID_LAYER"):
                REFERENCE.kv_owner(layer)
        for horizon in (0, 131073, True, 2.0, None):
            with self.assertRaisesRegex(ValueError, "INVALID_HORIZON"):
                REFERENCE.fp32_kv_payload_bytes(horizon)

    def test_confirmed_softcap(self):
        self.assertEqual(final_logit_softcap_reference(0), 0.0)
        self.assertAlmostEqual(final_logit_softcap_reference(30), 22.847824678672946, places=12)
        self.assertAlmostEqual(final_logit_softcap_reference(-30), -22.847824678672946, places=12)
        self.assertEqual(final_logit_softcap_reference(1000), 30.0)
        self.assertTrue(final_logit_softcap_reference(2) < final_logit_softcap_reference(3))

    def test_softcap_reject_nonfinite_and_non_numeric(self):
        for value in (math.inf, -math.inf, math.nan, True, "1", None, 10**400):
            with self.assertRaisesRegex(ValueError, "INVALID_LOGIT"):
                final_logit_softcap_reference(value)


if __name__ == "__main__":
    unittest.main()
