"""Focused Random Forest checks; all generated artifacts live in temporary directories.

Run from the repository root with:
    .venv\\Scripts\\python.exe -m unittest discover -s tests -v
"""
import contextlib
import copy
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "models"))
import random_forest as rf  # noqa: E402


def synthetic_data():
    """A reproducible, channel-disjoint table with metadata matching the shared builder."""
    rng = np.random.default_rng(42)
    rows = []
    for channel in range(16):
        for video in range(12):
            duration = 180 + 45 * video + 10 * channel
            signal = np.log1p(duration) + 0.04 * channel
            rows.append({
                "video_id": f"video_{channel}_{video}", "channel_id": f"channel_{channel}",
                "split": "train" if channel < 12 else "test",
                "split_random": "train" if video % 5 else "test",
                "engagement_rate": 0.005 * signal + rng.normal(0, 0.001),
                "log_views": 7 + signal + rng.normal(0, 0.1),
                "rel_log_views": 0.07 * (video - 5.5) + rng.normal(0, 0.1),
                "age_days": 30 + 20 * video, "publish_hour": (video + channel) % 24,
                "publish_weekday": video % 7, "publish_month": video + 1,
                "is_weekend": int(video % 7 >= 5), "log_duration": np.log1p(duration),
                "tags_count": video + 2, "has_captions": video % 2,
                "log_description_length": np.log1p(500 + video * 30),
                "has_link": 1, "hashtags_in_description": video % 4,
                "comments_disabled": 0, "title_length": 20 + video,
                "title_word_count": 3 + video % 4, "title_has_number": video % 2,
                "title_has_question": int(video % 3 == 0),
                "title_has_exclamation": int(video % 4 == 0),
                "title_uppercase_ratio": 0.05 * (video % 4), "title_has_emoji": 0,
                "title_has_brackets": 0, "hashtags_in_title": 0,
                "log_channel_subscribers": np.log1p(10000 + channel * 10000),
                "log_channel_video_count": np.log1p(100 + channel * 20),
                "log_channel_avg_views": np.log1p(20000 + channel * 5000),
                "channel_shorts_share": 0.02 * channel, "n_topics": 1,
                "topic_entertainment": int(channel % 2 == 0),
                "cat_entertainment": int(channel % 2 == 0),
                "cat_education": int(channel % 2 == 1),
            })
    return pd.DataFrame(rows)


def write_dataset(paths, frame):
    paths.data.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(paths.data, index=False)


def small_params(channel_weight=False):
    return {"n_estimators": 8, "max_depth": 4, "min_samples_leaf": 2,
            "min_samples_split": 4, "max_features": 0.7,
            "bootstrap": True, "max_samples": 0.8, "channel_weight": channel_weight}


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.paths = rf.Paths(Path(self.temp.name))
        self.frame = synthetic_data()
        write_dataset(self.paths, self.frame)

    def test_loading_preserves_shared_split_and_feature_order(self):
        frame, columns = rf.load_data(self.paths)
        self.assertEqual(len(frame), len(self.frame))
        self.assertEqual(columns, rf.feature_columns(self.frame))
        train = frame[frame["split"] == "train"]
        test = frame[frame["split"] == "test"]
        self.assertTrue(set(train["channel_id"]).isdisjoint(test["channel_id"]))
        excluded = {"video_id", "channel_id", "split", "split_random", *rf.TARGETS}
        self.assertTrue(excluded.isdisjoint(columns))
        for fset in rf.FEATURE_SETS:
            with self.subTest(feature_set=fset):
                chosen = rf.select_features(columns, fset)
                self.assertEqual(chosen, [c for c in columns if fset == "all" or "channel" not in c])

    def test_rejects_missing_required_columns(self):
        for column in ["video_id", "channel_id", "split", *rf.TARGETS]:
            with self.subTest(column=column):
                write_dataset(self.paths, self.frame.drop(columns=column))
                with self.assertRaises(ValueError):
                    rf.load_data(self.paths)

    def test_rejects_channel_overlap(self):
        bad = self.frame.copy()
        bad.loc[bad["split"] == "test", "channel_id"] = "channel_0"
        write_dataset(self.paths, bad)
        with self.assertRaises(ValueError):
            rf.load_data(self.paths)

    def test_rejects_outcomes_nonfinite_and_invalid_partition(self):
        bad_frames = []
        for outcome in ["views", "likes", "comments"]:
            bad_frames.append(self.frame.assign(**{outcome: 123}))
        for value in [np.inf, np.nan, "unexpected"]:
            bad = self.frame.copy()
            bad["log_duration"] = bad["log_duration"].astype(object)
            bad.loc[0, "log_duration"] = value
            bad_frames.append(bad)
        bad = self.frame.copy()
        bad.loc[0, "split"] = "validation"
        bad_frames.append(bad)
        for number, bad in enumerate(bad_frames):
            with self.subTest(case=number):
                write_dataset(self.paths, bad)
                with self.assertRaises(ValueError):
                    rf.load_data(self.paths)

    def test_subset_is_deterministic_and_keeps_whole_channels(self):
        train = self.frame[self.frame["split"] == "train"]
        a = rf.deterministic_channel_subset(train, 55)
        b = rf.deterministic_channel_subset(train, 55)
        pd.testing.assert_frame_equal(a, b)
        self.assertLessEqual(len(a), 55)
        self.assertGreater(len(a), 0)
        for channel in a["channel_id"].unique():
            self.assertEqual(set(a[a["channel_id"] == channel]["video_id"]),
                             set(train[train["channel_id"] == channel]["video_id"]))
        self.assertTrue(set(a["channel_id"]).issubset(train["channel_id"]))

    def test_permutation_sample_has_fixed_size_and_represents_every_channel(self):
        # Very uneven channel sizes exercise allocation caps and redistribution.
        rows = []
        for channel, count in enumerate([1, 2, 45, 100]):
            rows.extend({"channel_id": f"channel_{channel}", "video_id": f"v_{channel}_{i}"}
                        for i in range(count))
        frame = pd.DataFrame(rows)
        sample = rf.permutation_sample(frame, 17)
        self.assertEqual(len(sample), 17)
        self.assertEqual(set(sample["channel_id"]), set(frame["channel_id"]))
        self.assertFalse(sample["video_id"].duplicated().any())
        pd.testing.assert_frame_equal(sample, rf.permutation_sample(frame, 17))
        with self.assertRaises(ValueError):
            rf.permutation_sample(frame, 3)


class MethodologyTests(unittest.TestCase):
    def setUp(self):
        frame = synthetic_data()
        self.frame = frame[frame["split"] == "train"].reset_index(drop=True)
        self.groups = self.frame["channel_id"].to_numpy()
        self.columns = rf.feature_columns(self.frame)

    def test_repeated_grouped_folds_are_disjoint_covering_and_reproducible(self):
        folds = rf.cv_folds(self.groups, n_splits=5, repeats=2)
        again = rf.cv_folds(self.groups, n_splits=5, repeats=2)
        self.assertEqual(len(folds), 2)
        for repeat, repeated in zip(folds, again):
            self.assertEqual(len(repeat), 5)
            coverage = np.zeros(len(self.groups), dtype=int)
            for (fit, val), (fit_again, val_again) in zip(repeat, repeated):
                self.assertTrue(set(self.groups[fit]).isdisjoint(self.groups[val]))
                np.testing.assert_array_equal(fit, fit_again)
                np.testing.assert_array_equal(val, val_again)
                coverage[val] += 1
            np.testing.assert_array_equal(coverage, np.ones(len(self.groups), dtype=int))

    def test_metric_units_and_values_match_shared_definition(self):
        metric = rf.scores(np.array([1, 2, 3]), np.array([1, 2, 2]))
        self.assertAlmostEqual(metric["mae"], 1 / 3)
        self.assertAlmostEqual(metric["rmse"], np.sqrt(1 / 3))
        self.assertAlmostEqual(metric["r2"], 0.5)

    def test_cv_requires_enough_independent_channels(self):
        with self.assertRaises(ValueError):
            rf.cv_folds(self.groups, n_splits=13, repeats=1)

    def test_all_targets_and_features_fit_deterministically(self):
        for target in rf.TARGETS:
            for fset in rf.FEATURE_SETS:
                with self.subTest(target=target, feature_set=fset):
                    columns = rf.select_features(self.columns, fset)
                    X = self.frame[columns]
                    y = self.frame[target].to_numpy()
                    a = rf.fit_forest(X, y, self.groups, small_params(), jobs=1)
                    b = rf.fit_forest(X, y, self.groups, small_params(), jobs=1)
                    np.testing.assert_array_equal(a.predict(X), b.predict(X))
                    self.assertEqual(list(a.feature_names_in_), columns)

    def test_cross_validation_pools_oof_predictions_before_scoring(self):
        X = self.frame[self.columns]
        y = self.frame[rf.PRIMARY].to_numpy()
        folds = rf.cv_folds(self.groups, n_splits=3, repeats=2)
        actual = rf.cv_score(X, y, self.groups, folds, small_params(), jobs=1)
        expected = []
        for repeat in folds:
            prediction = np.empty_like(y)
            for fit, val in repeat:
                model = rf.fit_forest(X.iloc[fit], y[fit], self.groups[fit], small_params(), jobs=1)
                prediction[val] = model.predict(X.iloc[val])
            expected.append(rf.scores(y, prediction))
        for score in ["r2", "mae", "rmse"]:
            self.assertAlmostEqual(actual[f"cv_{score}"], np.mean([s[score] for s in expected]))

    def test_weighted_model_and_manual_feature_builder(self):
        values = {"title": "A test video 42?", "age_days": 180, "hour": 15,
                  "weekday": 1, "month": 6, "duration_sec": 900, "tags_count": 12,
                  "has_captions": True, "description_length": 1000, "has_link": True,
                  "hashtags_in_description": 3, "comments_disabled": False,
                  "subscribers": 100000, "video_count": 500, "avg_views": 20000,
                  "shorts_share": 0.1, "category": "entertainment", "topics": ["entertainment"]}
        row = rf.build_feature_row(self.columns, values)
        self.assertEqual(row.columns.tolist(), self.columns)
        self.assertTrue(np.isfinite(row.to_numpy()).all())
        self.assertAlmostEqual(row.loc[0, "log_duration"], np.log1p(900))
        for fset in rf.FEATURE_SETS:
            columns = rf.select_features(self.columns, fset)
            model = rf.fit_forest(self.frame[columns], self.frame[rf.PRIMARY].to_numpy(),
                                  self.groups, small_params(channel_weight=True), jobs=1)
            prediction = model.predict(row[columns])
            self.assertEqual(prediction.shape, (1,))
            self.assertTrue(np.isfinite(prediction[0]))

    def test_channel_weights_balance_channels_without_shrinking_bootstrap_size(self):
        # Recent scikit-learn versions use total sample weight in float max_samples.
        groups = np.repeat(["small", "medium", "large"], [2, 4, 8])
        weights = rf.channel_weights(groups)
        self.assertAlmostEqual(float(weights.sum()), len(groups))
        totals = [float(weights[groups == group].sum()) for group in np.unique(groups)]
        np.testing.assert_allclose(totals, np.repeat(len(groups) / 3, 3))
        X = pd.DataFrame({"feature": np.arange(len(groups), dtype=float)})
        model = rf.fit_forest(X, np.arange(len(groups), dtype=float), groups,
                              small_params(channel_weight=True), jobs=1)
        for sample in model.estimators_samples_:
            self.assertLessEqual(abs(len(sample) - len(groups) * 0.8), 1)


class SharedResultsTests(unittest.TestCase):
    def test_replacing_forest_rows_preserves_other_models_without_duplicates(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "results.csv"
            existing = pd.DataFrame([
                {"model": model, "target": target, "feature_set": fset,
                 "r2": 0.125, "mae": 0.02, "rmse": 0.03}
                for model in ["mean_baseline", "linear_regression", "ridge", "lasso",
                              "decision_tree", "gradient_boosting"]
                for target in rf.TARGETS for fset in rf.FEATURE_SETS
            ])
            existing.to_csv(path, index=False)
            rows = [{"model": "random_forest", "target": target, "feature_set": fset,
                     "r2": 0.2, "mae": 0.015, "rmse": 0.025}
                    for target in rf.TARGETS for fset in rf.FEATURE_SETS]
            for _ in range(2):
                rf.update_results_csv(path, rows, ["random_forest"])
            actual = pd.read_csv(path)
            pd.testing.assert_frame_equal(actual[actual["model"] != "random_forest"].reset_index(drop=True),
                                          existing)
            mine = actual[actual["model"] == "random_forest"]
            self.assertEqual(len(mine), 6)
            self.assertFalse(mine.duplicated(["model", "target", "feature_set"]).any())


class InterfaceTableTests(unittest.TestCase):
    def test_mixed_max_features_table_serializes_to_arrow_without_changing_source(self):
        import pyarrow as pa

        frame = pd.DataFrame({"max_features": [0.5, "sqrt", None],
                              "cv_r2": [0.1234567, 0.25, np.nan]})
        original = frame.copy(deep=True)
        displayed = rf.display_table(frame)
        arrow = pa.Table.from_pandas(displayed, preserve_index=False)

        self.assertEqual(arrow.num_rows, 3)
        self.assertEqual(arrow.column("max_features").to_pylist()[:2], ["0.5", "sqrt"])
        self.assertAlmostEqual(displayed.loc[0, "cv_r2"], 0.12346)
        pd.testing.assert_frame_equal(frame, original)


class SmokeIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.paths = rf.Paths(cls.root, smoke=True)
        write_dataset(cls.paths, synthetic_data())
        cls.official_bundle = cls.root / "models" / "random_forest.joblib"
        cls.official_results = cls.root / "reports" / "results.csv"
        cls.official_bundle.parent.mkdir(parents=True, exist_ok=True)
        cls.official_results.parent.mkdir(parents=True, exist_ok=True)
        cls.official_bundle.write_bytes(b"official-model-must-remain-unchanged")
        cls.official_results.write_text("model,target,feature_set,r2\nridge,log_views,all,0.5\n", encoding="utf-8")
        cls.result_before = cls.official_results.read_bytes()
        cls.bundle_before = cls.official_bundle.read_bytes()
        with contextlib.redirect_stdout(io.StringIO()):
            cls.bundle = rf.train(cls.paths, force=True, jobs=1)

    def test_smoke_writes_all_six_models_and_analysis_without_touching_official_outputs(self):
        self.assertEqual(len(self.bundle["models"]), 6)
        self.assertEqual(len(self.bundle["results"]), 6)
        result_rows = pd.DataFrame(self.bundle["results"])
        self.assertFalse(result_rows.duplicated(["target", "feature_set", "model"]).any())
        self.assertTrue(np.isfinite(result_rows[["r2", "mae", "rmse", "train_r2", "cv_r2"]]).all().all())
        self.assertEqual(self.official_bundle.read_bytes(), self.bundle_before)
        self.assertEqual(self.official_results.read_bytes(), self.result_before)
        self.assertNotEqual(self.paths.bundle, self.official_bundle)
        for target in rf.TARGETS:
            for fset in rf.FEATURE_SETS:
                key = f"{target}|{fset}|random_forest"
                self.assertIn(key, self.bundle["models"])
                for prefix in ["diagnostics", "importance", "overfitting"]:
                    self.assertTrue((self.paths.out / f"{prefix}_{target}_{fset}.png").exists())
        self.assertTrue((self.paths.out / "feature_importance.csv").exists())
        self.assertTrue((self.paths.out / "overfitting_analysis.csv").exists())

    def test_serialization_and_compatible_cache_skip_fitting(self):
        loaded = rf.load_bundle(self.paths)
        self.assertIsNotNone(loaded)
        checksum = rf.dataset_fingerprint(self.paths.data)
        self.assertTrue(rf.compatible_bundle(loaded, checksum, smoke=True))
        frame, _ = rf.load_data(self.paths)
        for target in rf.TARGETS:
            for fset in rf.FEATURE_SETS:
                key = f"{target}|{fset}|random_forest"
                X = frame[self.bundle["feats"][fset]].iloc[:3]
                np.testing.assert_array_equal(loaded["models"][key].predict(X),
                                              self.bundle["models"][key].predict(X))
        with patch.object(rf, "fit_forest", side_effect=AssertionError("cache retrained")):
            with contextlib.redirect_stdout(io.StringIO()):
                cached = rf.train(self.paths, jobs=1)
        self.assertEqual(cached["trained_at"], loaded["trained_at"])

    def test_cache_rejects_changed_dataset_version_and_mode(self):
        checksum = rf.dataset_fingerprint(self.paths.data)
        self.assertFalse(rf.compatible_bundle(self.bundle, "changed-checksum", smoke=True))
        self.assertFalse(rf.compatible_bundle({**self.bundle, "version": -1}, checksum, smoke=True))
        self.assertFalse(rf.compatible_bundle(self.bundle, checksum, smoke=False))

    def test_corrupted_bundle_is_handled_without_obscure_exception(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = rf.Paths(Path(directory))
            paths.bundle.parent.mkdir(parents=True, exist_ok=True)
            paths.bundle.write_bytes(b"not-a-valid-joblib-file")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertIsNone(rf.load_bundle(paths))

    def test_cache_rejects_wrong_model_keys_feature_order_and_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = rf.Paths(Path(directory), smoke=True)
            write_dataset(paths, synthetic_data())
            paths.bundle.parent.mkdir(parents=True, exist_ok=True)
            for case in ["wrong_key", "feature_order", "missing_metadata", "missing_tuning",
                         "missing_feature_cols", "missing_channel_presets", "library_version"]:
                with self.subTest(case=case):
                    bundle = copy.deepcopy(self.bundle)
                    if case == "wrong_key":
                        key = next(iter(bundle["models"]))
                        bundle["models"]["wrong|configuration|random_forest"] = bundle["models"].pop(key)
                    elif case == "feature_order":
                        bundle["feats"]["all"] = list(reversed(bundle["feats"]["all"]))
                    elif case.startswith("missing_"):
                        bundle.pop(case.removeprefix("missing_"))
                    else:
                        bundle["sklearn_version"] = "incompatible-version"
                    joblib.dump(bundle, paths.bundle)
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertIsNone(rf.load_bundle(paths))

    def test_streamlit_missing_model_gives_an_actionable_error(self):
        from streamlit.testing.v1 import AppTest

        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"DM_ROOT": directory}):
                app = AppTest.from_file(ROOT / "src" / "models" / "random_forest.py",
                                        default_timeout=30).run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 1)
        self.assertIn("No trained Random Forest", app.error[0].value)
        self.assertTrue(any("random_forest.py train" in element.value for element in app.code))

    def test_streamlit_predicts_with_all_six_saved_configurations(self):
        from streamlit.testing.v1 import AppTest

        # Give the synthetic smoke artifact the official schema in a second, isolated root.
        # This is an inference fixture; it is never reported as an official experiment.
        with tempfile.TemporaryDirectory() as directory:
            paths = rf.Paths(Path(directory))
            write_dataset(paths, synthetic_data())
            paths.bundle.parent.mkdir(parents=True, exist_ok=True)
            fixture = {**self.bundle, "smoke": False}
            joblib.dump(fixture, paths.bundle)
            paths.results.parent.mkdir(parents=True, exist_ok=True)
            pd.DataFrame(fixture["results"]).to_csv(paths.results, index=False)
            with patch.dict(os.environ, {"DM_ROOT": directory}):
                app = AppTest.from_file(ROOT / "src" / "models" / "random_forest.py",
                                        default_timeout=30).run()
                self.assertEqual(len(app.exception), 0)
                self.assertEqual(len(app.error), 0)
                self.assertEqual(len(app.tabs), 5)
                for target in rf.TARGETS:
                    for fset in rf.FEATURE_SETS:
                        with self.subTest(target=target, feature_set=fset):
                            next(widget for widget in app.selectbox if widget.label == "Target").set_value(target)
                            next(widget for widget in app.radio if widget.label == "Features").set_value(fset)
                            app.run()
                            self.assertEqual(len(app.exception), 0)
                            self.assertEqual(len(app.error), 0)
                            self.assertTrue(any(widget.label == "Random Forest" for widget in app.metric))

    def test_report_cli_reads_saved_smoke_results_without_retraining(self):
        before = self.paths.bundle.stat().st_mtime_ns
        completed = subprocess.run(
            [sys.executable, str(ROOT / "src" / "models" / "random_forest.py"),
             "report", "--root", str(self.root), "--smoke"],
            capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("engagement_rate", completed.stdout)
        self.assertIn("random_forest", completed.stdout)
        self.assertEqual(self.paths.bundle.stat().st_mtime_ns, before)


if __name__ == "__main__":
    unittest.main()
