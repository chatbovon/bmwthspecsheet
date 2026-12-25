import json
import os
import re
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRATCH_DIR = os.path.join(ROOT_DIR, "scratch")
if SCRATCH_DIR not in sys.path:
    sys.path.insert(0, SCRATCH_DIR)

import compare_th_en_db as cmp_audit


def load_json(rel_path):
    with open(os.path.join(ROOT_DIR, rel_path), "r", encoding="utf-8") as f:
        return json.load(f)


def has_thai_chars(text):
    return bool(re.search(r"[\u0e00-\u0e7f]", str(text or "")))


class TestDatabaseParity(unittest.TestCase):
    """Strict TH/EN structural, option, image, and language-purity checks (Rule 8)."""

    def _assert_db_pair_parity(self, th_file, en_file):
        db_th = load_json(th_file)
        db_en = load_json(en_file)

        self.assertEqual(
            len(db_th), len(db_en),
            f"{th_file} vs {en_file}: brochure count mismatch ({len(db_th)} vs {len(db_en)})",
        )

        # Ensure zero Thai characters leaked into EN database
        en_thai_leaks = []
        for b in db_en:
            for m in b.get("models", []):
                for c in m.get("specifications", []):
                    if has_thai_chars(c.get("category")):
                        en_thai_leaks.append((m.get("model_name"), "category", c.get("category")))
                    for d in c.get("details", []):
                        if has_thai_chars(d.get("topic")) or has_thai_chars(d.get("value")):
                            en_thai_leaks.append((m.get("model_name"), d.get("topic"), d.get("value")))
        self.assertEqual(
            en_thai_leaks, [],
            f"Thai text leaked into {en_file}: {en_thai_leaks[:5]}",
        )

        # Match models by (series, model_name, local_pack)
        def extract_models(db):
            out = {}
            for b in db:
                ser = b.get("series", "")
                for m in b.get("models", []):
                    mn = m.get("model_name", "")
                    lp = ""
                    for c in m.get("specifications", []):
                        for d in c.get("details", []):
                            t = str(d.get("topic", "")).lower()
                            if "local pack" in t or "รหัสแพ็กเกจ" in t:
                                lp = str(d.get("value", "")).strip()
                    key = (ser, mn, lp)
                    out.setdefault(key, []).append(m)
            return out

        m_th = extract_models(db_th)
        m_en = extract_models(db_en)

        self.assertEqual(
            set(m_th.keys()), set(m_en.keys()),
            f"Model key mismatch in {th_file} vs {en_file}: "
            f"Only TH={set(m_th) - set(m_en)}, Only EN={set(m_en) - set(m_th)}",
        )

        dir_cache = {}

        def assert_image_exists_exact_case(rel_img_path, ctx):
            if not rel_img_path or rel_img_path.startswith("http"):
                return
            full_path = os.path.join(ROOT_DIR, rel_img_path.replace("/", os.sep))
            self.assertTrue(os.path.exists(full_path), f"Missing image file ({ctx}): {rel_img_path}")
            parent = os.path.dirname(full_path)
            if parent not in dir_cache:
                dir_cache[parent] = set(os.listdir(parent))
            self.assertIn(
                os.path.basename(full_path), dir_cache[parent],
                f"Case-sensitivity mismatch on disk ({ctx}): {rel_img_path}",
            )

        for key in sorted(m_th.keys()):
            list_th = m_th[key]
            list_en = m_en[key]
            self.assertEqual(len(list_th), len(list_en), f"Duplicate count mismatch for {key}")
            for mt, me in zip(list_th, list_en):
                self.assertEqual(
                    mt.get("images") or {}, me.get("images") or {},
                    f"Image mapping mismatch for {key}",
                )
                self.assertEqual(
                    mt.get("image_status"), me.get("image_status"),
                    f"image_status mismatch for {key}",
                )
                for color_key, img_path in (mt.get("images") or {}).items():
                    assert_image_exists_exact_case(img_path, f"{key}:{color_key}")

                sp_th = mt.get("specifications", [])
                sp_en = me.get("specifications", [])
                self.assertEqual(len(sp_th), len(sp_en), f"Category count mismatch for {key}")
                for ci, (ct, ce) in enumerate(zip(sp_th, sp_en)):
                    dt = ct.get("details", [])
                    de = ce.get("details", [])
                    self.assertEqual(
                        len(dt), len(de),
                        f"Topic count mismatch for {key} cat[{ci}] ({ce.get('category')})",
                    )
                    for ri, (rt, re_) in enumerate(zip(dt, de)):
                        vt = str(rt.get("value", "")).strip()
                        ve = str(re_.get("value", "")).strip()
                        if vt in ("■", "-") or ve in ("■", "-"):
                            self.assertEqual(
                                vt, ve,
                                f"Option symbol mismatch for {key} [{ce.get('category')}] row {ri}: TH={vt!r} vs EN={ve!r}",
                            )

    def test_master_db_parity(self):
        self._assert_db_pair_parity("bmw_master_specs.json", "bmw_master_specs_en.json")

    def test_custom_db_parity(self):
        self._assert_db_pair_parity("bmw_custom_specs.json", "bmw_custom_specs_en.json")


class TestConfigAndRule10(unittest.TestCase):
    """Validates JSON config schemas and Rule 10 (no hardcoded model exceptions)."""

    def test_compare_enhancements_valid_and_symmetric(self):
        data = load_json("compare_enhancements.json")
        models = data.get("models", {})
        self.assertGreater(len(models), 0)
        for model_name, entry in models.items():
            self.assertEqual(
                len(entry.get("th", [])), len(entry.get("en", [])),
                f"TH/EN enhancement count mismatch for {model_name}",
            )

    def test_manual_overrides_valid_json(self):
        data = load_json("manual_overrides.json")
        self.assertIsInstance(data, dict)

    def test_no_model_specific_pdf_hardcodes_in_extractor(self):
        extractor_path = os.path.join(ROOT_DIR, "mineru_extractor.py")
        with open(extractor_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        hits = [
            f"L{i}: {l.strip()}"
            for i, l in enumerate(lines, 1)
            if re.search(r"\bif\b.*in\s+pdf_name", l)
        ]
        self.assertEqual(
            hits, [],
            f"Rule 10 violation — hardcoded model/PDF checks found in mineru_extractor.py: {hits}",
        )


class TestCompareAuditHelpers(unittest.TestCase):
    """Unit tests for scratch/compare_th_en_db.py normalization & comparison helpers."""

    def test_normalize_thai_pua(self):
        self.assertEqual(cmp_audit.normalize_thai_pua("18 กุมภาพันธ\uf70e 2568"), "18 กุมภาพันธ์ 2568")

    def test_extract_digits_preserves_decimals_and_normalizes_dates(self):
        self.assertEqual(cmp_audit.extract_digits("10"), ["10"])
        self.assertEqual(cmp_audit.extract_digits("10.0"), ["10"])
        self.assertEqual(cmp_audit.extract_digits("10.1"), ["10.1"])
        self.assertNotEqual(cmp_audit.extract_digits("10"), cmp_audit.extract_digits("10.1"))
        self.assertEqual(
            cmp_audit.extract_digits("18 กุมภาพันธ\uf70e 2568"),
            cmp_audit.extract_digits("18 February 2025"),
        )

    def test_clean_value_dash_and_date_normalization(self):
        self.assertEqual(
            cmp_audit.clean_value("150 / 204 / 5,000 - 6,500"),
            cmp_audit.clean_value("150 / 204 / 5,000 – 6,500"),
        )
        self.assertEqual(
            cmp_audit.clean_value("18 กุมภาพันธ\uf70e 2568"),
            cmp_audit.clean_value("18 February 2025"),
        )


if __name__ == "__main__":
    unittest.main()
