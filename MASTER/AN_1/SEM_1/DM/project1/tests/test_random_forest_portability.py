"""Portable dataset fingerprints and metadata-only migration; no production files touched."""
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import joblib
import numpy as np
import pandas as pd

from test_random_forest import rf, small_params, synthetic_data


class FingerprintTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def fingerprint(self, name, content):
        path = self.root / name
        path.write_bytes(content)
        return rf.dataset_fingerprint(path)

    def test_lf_crlf_and_mixed_line_endings_have_the_same_fingerprint(self):
        lf = "id,title,value\n1,Știință,2.5\n2,test,3.0\n".encode("utf-8")
        expected = {"algorithm": rf.DATA_FINGERPRINT_ALGORITHM,
                    "hexdigest": hashlib.sha256(lf).hexdigest()}
        self.assertEqual(expected, self.fingerprint("lf.csv", lf))
        self.assertEqual(expected, self.fingerprint("crlf.csv", lf.replace(b"\n", b"\r\n")))
        self.assertEqual(expected, self.fingerprint("mixed.csv", lf.replace(b"\n", b"\r\n", 1)))

    def test_normalization_handles_a_long_line_and_crlf_at_a_read_boundary(self):
        lf = b"x" * ((1 << 20) - 1) + b"\nnext,line\n"
        self.assertEqual(self.fingerprint("lf.csv", lf),
                         self.fingerprint("crlf.csv", lf.replace(b"\n", b"\r\n")))

    def test_real_content_changes_are_not_normalized_away(self):
        original = b"id,value\n1,2.5\n2,3.0\n"
        baseline = self.fingerprint("original.csv", original)
        changes = {
            "value": b"id,value\n1,2.6\n2,3.0\n",
            "order": b"id,value\n2,3.0\n1,2.5\n",
            "whitespace": b"id,value\n1, 2.5\n2,3.0\n",
            "final_newline": original.rstrip(b"\n"),
            "standalone_cr": original.replace(b"2.5", b"2\r.5"),
            "utf8_bom": b"\xef\xbb\xbf" + original,
        }
        for name, content in changes.items():
            with self.subTest(change=name):
                self.assertNotEqual(baseline, self.fingerprint(name + ".csv", content))


class BundlePortabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frame = synthetic_data()
        cls.lf = cls.frame.to_csv(index=False, lineterminator="\n").encode("utf-8")
        cls.crlf = cls.lf.replace(b"\n", b"\r\n")
        training = cls.frame[cls.frame["split"] == "train"]
        groups = training["channel_id"].to_numpy()
        columns = rf.feature_columns(cls.frame)
        feats = {fset: rf.select_features(columns, fset) for fset in rf.FEATURE_SETS}
        models, selected, results = {}, {}, []
        params = {**small_params(), "n_estimators": 2}
        for target in rf.TARGETS:
            for fset in rf.FEATURE_SETS:
                key = f"{target}|{fset}"
                model = rf.fit_forest(training[feats[fset]], training[target].to_numpy(),
                                      groups, params, jobs=1)
                models[key + "|random_forest"] = model
                selected[key] = dict(params)
                results.append({"target": target, "feature_set": fset, "model": rf.MODEL,
                                "train_r2": .5, "cv_r2": .4, "r2": .3, "mae": .1, "rmse": .2})
        cls.base = {
            "version": rf.VERSION, "protocol": rf.PROTOCOL, "smoke": False,
            "sklearn_version": rf.sklearn.__version__, "trained_at": "2026-11-09T08:59:05+00:00",
            "data_md5": hashlib.md5(cls.lf).hexdigest(),
            "feature_cols": columns, "feats": feats, "columns": feats,
            "category_features": [name for name in columns if name.startswith("cat_")],
            "topic_features": [name for name in columns if name.startswith("topic_")],
            "channel_presets": {}, "train_means": {t: float(training[t].mean()) for t in rf.TARGETS},
            "models": models, "selected_params": selected, "results": results,
            "metadata": {"seed": 42, "elapsed_seconds": 123.0},
            "importance": pd.DataFrame(), "overfitting": pd.DataFrame(), "tuning": pd.DataFrame(),
        }

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.paths = rf.Paths(Path(self.temp.name))
        self.paths.data.parent.mkdir(parents=True, exist_ok=True)
        self.paths.data.write_bytes(self.lf)
        self.paths.bundle.parent.mkdir(parents=True, exist_ok=True)
        self.paths.out.mkdir(parents=True, exist_ok=True)
        self.bundle = copy.deepcopy(self.base)
        self.bundle["data_fingerprint"] = rf.dataset_fingerprint(self.paths.data)

    def save(self, bundle=None):
        joblib.dump(self.bundle if bundle is None else bundle, self.paths.bundle, compress=3)

    def saved_reports(self, bundle):
        summary = {key: bundle[key] for key in ("version", "protocol", "smoke", "sklearn_version",
                                               "trained_at", "data_md5", "metadata",
                                               "selected_params", "results")}
        if "data_fingerprint" in bundle:
            summary["data_fingerprint"] = bundle["data_fingerprint"]
        (self.paths.out / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
        (self.paths.out / "report.md").write_text(
            f"# Random Forest experiment\n\nTrained: {bundle['trained_at']}. "
            f"Dataset MD5: {chr(96)}{bundle['data_md5']}{chr(96)}.\n\n## Final evaluation\n"
            "Measured metrics must remain unchanged.\n", encoding="utf-8")
        for name in ("feature_importance.csv", "comparison.csv", "diagnostics.png"):
            (self.paths.out / name).write_bytes(b"preserved-analytical-output")
        self.paths.results.write_bytes(b"model,target,r2\nridge,log_views,0.5\n")

    def assert_models_preserved(self, before, after):
        """Check fitted state exactly, excluding only unused structured-array padding."""
        self.assertEqual(set(before), set(after))
        for key, model in before.items():
            migrated = after[key]
            self.assertEqual(model.get_params(deep=True), migrated.get_params(deep=True))
            original_metadata = {name: value for name, value in vars(model).items()
                                 if name != "estimators_"}
            migrated_metadata = {name: value for name, value in vars(migrated).items()
                                 if name != "estimators_"}
            self.assertEqual(joblib.hash(original_metadata), joblib.hash(migrated_metadata))
            self.assertEqual(len(model.estimators_), len(migrated.estimators_))
            for original_tree, migrated_tree in zip(model.estimators_, migrated.estimators_):
                original_metadata = {name: value for name, value in vars(original_tree).items()
                                     if name != "tree_"}
                migrated_metadata = {name: value for name, value in vars(migrated_tree).items()
                                     if name != "tree_"}
                self.assertEqual(joblib.hash(original_metadata), joblib.hash(migrated_metadata))
                original_state = original_tree.tree_.__getstate__()
                migrated_state = migrated_tree.tree_.__getstate__()
                self.assertEqual(set(original_state), set(migrated_state))
                for name, value in original_state.items():
                    actual = migrated_state[name]
                    if name == "nodes":
                        self.assertEqual(value.dtype, actual.dtype)
                        self.assertEqual(value.shape, actual.shape)
                        for field in value.dtype.names:
                            np.testing.assert_array_equal(value[field], actual[field])
                    elif isinstance(value, np.ndarray):
                        np.testing.assert_array_equal(value, actual)
                    else:
                        self.assertEqual(value, actual)

    def test_saved_models_load_for_lf_and_crlf_without_fitting_or_mutating_the_artifact(self):
        self.save()
        before = self.paths.bundle.read_bytes()
        stamp = self.paths.bundle.stat().st_mtime_ns
        with patch.object(rf, "fit_forest", side_effect=AssertionError("Unexpected retraining")):
            lf_bundle = rf.load_bundle(self.paths)
            self.paths.data.write_bytes(self.crlf)
            crlf_bundle = rf.load_bundle(self.paths)
            self.assertIsNotNone(lf_bundle)
            self.assertIsNotNone(crlf_bundle)
            # Isolate cache behavior from report generation: this fixture only supplies model metadata.
            with patch.object(rf, "write_reports"), patch.object(rf, "update_results_csv"):
                with contextlib.redirect_stdout(io.StringIO()):
                    cached = rf.train(self.paths, jobs=1)
        self.assertEqual(cached["trained_at"], self.bundle["trained_at"])
        self.assertEqual(self.paths.bundle.read_bytes(), before)
        self.assertEqual(self.paths.bundle.stat().st_mtime_ns, stamp)
        for key, model in lf_bundle["models"].items():
            fset = key.split("|")[1]
            X = self.frame[lf_bundle["feats"][fset]].iloc[:4]
            np.testing.assert_array_equal(model.predict(X), crlf_bundle["models"][key].predict(X))

    def test_modified_dataset_is_rejected_even_if_the_legacy_md5_matches(self):
        self.save()
        modified = self.lf.replace(b"video_0_0", b"video_changed", 1)
        self.paths.data.write_bytes(modified)
        self.bundle["data_md5"] = hashlib.md5(modified).hexdigest()
        self.save()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(rf.load_bundle(self.paths))
        self.assertFalse(rf.compatible_bundle(self.bundle, rf.dataset_fingerprint(self.paths.data)))

    def test_unknown_fingerprint_algorithm_and_missing_fingerprint_are_rejected(self):
        current = rf.dataset_fingerprint(self.paths.data)
        for fingerprint in ({"algorithm": "unknown", "hexdigest": current["hexdigest"]}, None):
            with self.subTest(fingerprint=fingerprint):
                invalid = {**self.bundle, "data_fingerprint": fingerprint}
                self.assertFalse(rf.compatible_bundle(invalid, current))

    def test_legacy_lf_and_crlf_artifacts_migrate_without_changing_any_models_or_results(self):
        for trained_bytes, current_bytes in ((self.lf, self.crlf), (self.crlf, self.lf)):
            with self.subTest(training_line_endings="CRLF" if trained_bytes == self.crlf else "LF"):
                legacy = copy.deepcopy(self.base)
                legacy["data_md5"] = hashlib.md5(trained_bytes).hexdigest()
                self.paths.data.write_bytes(current_bytes)
                self.save(legacy)
                self.saved_reports(legacy)
                original_data = self.paths.data.read_bytes()
                preserved = {path: path.read_bytes() for path in [
                    self.paths.results, self.paths.out / "feature_importance.csv",
                    self.paths.out / "comparison.csv", self.paths.out / "diagnostics.png"]}
                with patch.object(rf, "fit_forest", side_effect=AssertionError("Migration retrained")):
                    with contextlib.redirect_stdout(io.StringIO()):
                        migrated = rf.migrate_bundle_fingerprint(self.paths)
                loaded = rf.load_bundle(self.paths)
                self.assertIsNotNone(loaded)
                self.assertEqual(migrated["data_fingerprint"], rf.dataset_fingerprint(self.paths.data))
                self.assert_models_preserved(legacy["models"], loaded["models"])
                for field in ("selected_params", "results", "trained_at", "data_md5", "train_means"):
                    self.assertEqual(loaded[field], legacy[field])
                for key, model in legacy["models"].items():
                    fset = key.split("|")[1]
                    X = self.frame[legacy["feats"][fset]].iloc[:4]
                    np.testing.assert_array_equal(model.predict(X), loaded["models"][key].predict(X))
                self.assertEqual(self.paths.data.read_bytes(), original_data)
                for path, original in preserved.items():
                    self.assertEqual(path.read_bytes(), original)
                summary = json.loads((self.paths.out / "summary.json").read_text(encoding="utf-8"))
                self.assertEqual(summary["data_fingerprint"], loaded["data_fingerprint"])
                self.assertEqual(summary["results"], legacy["results"])
                report = (self.paths.out / "report.md").read_text(encoding="utf-8")
                self.assertIn("Measured metrics must remain unchanged.", report)
                self.assertIn(loaded["data_fingerprint"]["hexdigest"], report)
                self.assertIn("scikit-learn==" + loaded["sklearn_version"], report)

    def test_repeated_migration_is_idempotent_and_reading_never_rewrites_a_bundle(self):
        self.save()
        before = self.paths.bundle.read_bytes()
        stamp = self.paths.bundle.stat().st_mtime_ns
        with patch.object(rf, "fit_forest", side_effect=AssertionError("Migration retrained")):
            with contextlib.redirect_stdout(io.StringIO()):
                migrated = rf.migrate_bundle_fingerprint(self.paths)
            loaded = rf.load_bundle(self.paths)
        self.assertIsNotNone(loaded)
        self.assertEqual(migrated["data_fingerprint"], self.bundle["data_fingerprint"])
        self.assertEqual(before, self.paths.bundle.read_bytes())
        self.assertEqual(stamp, self.paths.bundle.stat().st_mtime_ns)

    def test_failed_legacy_migration_rejects_changed_data_and_preserves_all_files(self):
        legacy = copy.deepcopy(self.base)
        self.save(legacy)
        self.saved_reports(legacy)
        self.paths.data.write_bytes(self.lf.replace(b"video_0_0", b"changed_video", 1))
        files = [self.paths.bundle, self.paths.data, self.paths.results,
                 *self.paths.out.iterdir()]
        before = {path: path.read_bytes() for path in files}
        with patch.object(rf, "fit_forest", side_effect=AssertionError("Migration retrained")):
            with self.assertRaises(ValueError):
                rf.migrate_bundle_fingerprint(self.paths)
        for path, original in before.items():
            self.assertEqual(path.read_bytes(), original)

    def test_canonical_mismatch_cannot_fall_back_to_matching_raw_md5(self):
        self.bundle["data_fingerprint"] = {
            "algorithm": rf.DATA_FINGERPRINT_ALGORITHM, "hexdigest": "0" * 64}
        self.save()
        before = self.paths.bundle.read_bytes()
        with self.assertRaises(ValueError):
            rf.migrate_bundle_fingerprint(self.paths)
        self.assertEqual(self.paths.bundle.read_bytes(), before)

    def test_migration_rejects_incompatible_sklearn_version_without_overwriting(self):
        legacy = copy.deepcopy(self.base)
        legacy["sklearn_version"] = "incompatible"
        self.save(legacy)
        before = self.paths.bundle.read_bytes()
        with self.assertRaises(ValueError):
            rf.migrate_bundle_fingerprint(self.paths)
        self.assertEqual(self.paths.bundle.read_bytes(), before)

    def test_train_with_a_legacy_bundle_never_silently_retrains_or_changes_files(self):
        legacy = copy.deepcopy(self.base)
        self.save(legacy)
        self.saved_reports(legacy)
        before = {path: path.read_bytes() for path in [
            self.paths.bundle, self.paths.data, self.paths.results, *self.paths.out.iterdir()]}
        with patch.object(rf, "fit_forest", side_effect=AssertionError("Unexpected retraining")):
            with contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(ValueError, "migrate"):
                    rf.train(self.paths, jobs=1)
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)

    def test_invalid_summary_json_aborts_migration_before_replacing_the_saved_bundle(self):
        legacy = copy.deepcopy(self.base)
        self.save(legacy)
        self.saved_reports(legacy)
        (self.paths.out / "summary.json").write_text("{not valid json", encoding="utf-8")
        before = {path: path.read_bytes() for path in [
            self.paths.bundle, self.paths.data, self.paths.results, *self.paths.out.iterdir()]}
        with patch.object(rf, "fit_forest", side_effect=AssertionError("Unexpected retraining")):
            with self.assertRaises(ValueError):
                rf.migrate_bundle_fingerprint(self.paths)
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)
        self.assertFalse(self.paths.bundle.with_suffix(".joblib.tmp").exists())


if __name__ == "__main__":
    unittest.main()
