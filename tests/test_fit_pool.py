"""
Unit tests for scripts/fit_pool.py: fits run in worker processes, and
fits read back from the cache, are the same to the last bit as a fit made
here, and the cache key moves with anything the fit depends on.

Run with:  .venv/bin/python -m unittest tests.test_fit_pool -v
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import chase_model as cm  # noqa: E402
import fit_pool  # noqa: E402
from test_chase_model import synthetic_takes  # noqa: E402


def jobs(seeds=(0, 1), n=2000):
    out = []
    for seed in seeds:
        takes = synthetic_takes(n=n, seed=seed)
        out.append((cm.called_strike_features(takes), takes["was_called_strike"]))
    return out


def plain_fit(features, outcomes):
    return cm.new_called_strike_model().fit(features, outcomes)


class FitPoolCase(unittest.TestCase):

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cache = Path(folder.name) / "fits"
        patcher = mock.patch.object(fit_pool, "CACHE_DIR", self.cache)
        patcher.start()
        self.addCleanup(patcher.stop)

    def settings(self, **values):
        patcher = mock.patch.dict(os.environ, values)
        patcher.start()
        self.addCleanup(patcher.stop)


class TestSameBits(FitPoolCase):

    def test_workers_give_the_plain_fit_to_the_last_bit(self):
        self.settings(CHASEPLUS_FIT_WORKERS="2", CHASEPLUS_FIT_CACHE="0")
        given = jobs()
        for job, model in zip(given, fit_pool.fit_all(given)):
            plain = plain_fit(*job)
            self.assertTrue(np.array_equal(model.coef_, plain.coef_))
            self.assertEqual(model.feature_names_, plain.feature_names_)
            self.assertEqual(model.converged_, plain.converged_)
            self.assertEqual(model.n_iter_, plain.n_iter_)
            features = job[0]
            self.assertTrue(np.array_equal(model.predict_proba(features),
                                           plain.predict_proba(features)))
        self.assertFalse(self.cache.exists())


def stand_in_fit(features, outcomes, settings):
    """fit_parts' shape without the solver: awkward floats included."""
    rng = np.random.default_rng(len(features) + int(np.sum(outcomes)))
    coefficients = rng.normal(size=47)
    coefficients[:4] = [-0.0, 5e-324, 1.7e308, -1e-300]
    names = [f"column_{position}" for position in range(47)]
    return coefficients, names, False, 1234


class TestCache(FitPoolCase):

    def test_a_fit_read_back_is_the_fit_that_was_saved(self):
        self.settings(CHASEPLUS_FIT_WORKERS="1", CHASEPLUS_FIT_CACHE="1")
        given = jobs(seeds=(3, 4))
        with mock.patch.object(fit_pool, "fit_parts", side_effect=stand_in_fit):
            first = fit_pool.fit_all(given)
        self.assertEqual(len(list(self.cache.glob("*.npz"))), 2)
        self.assertEqual(list(self.cache.glob("*partial*")), [])
        with mock.patch.object(fit_pool, "fit_parts",
                               side_effect=AssertionError("fit again")):
            again = fit_pool.fit_all(given)
        for one, two in zip(first, again):
            self.assertTrue(np.array_equal(one.coef_.view(np.uint64),
                                           two.coef_.view(np.uint64)))
            self.assertEqual(one.feature_names_, two.feature_names_)
            self.assertEqual((two.converged_, two.n_iter_), (False, 1234))

    def test_only_the_missing_fits_are_made(self):
        self.settings(CHASEPLUS_FIT_WORKERS="1", CHASEPLUS_FIT_CACHE="1")
        given = jobs(seeds=(5, 6))
        with mock.patch.object(fit_pool, "fit_parts",
                               side_effect=stand_in_fit) as made:
            fit_pool.fit_all(given[:1])
            fit_pool.fit_all(given)
        self.assertEqual(made.call_count, 2)


class TestKey(FitPoolCase):

    def setUp(self):
        super().setUp()
        self.features, self.outcomes = jobs(seeds=(7,))[0]
        self.base = cm.new_called_strike_model().get_params()
        self.key = fit_pool.fit_key(self.features, self.outcomes, self.base)

    def test_same_inputs_same_key(self):
        self.assertEqual(
            self.key,
            fit_pool.fit_key(self.features.copy(), self.outcomes.copy(), dict(self.base)))

    def test_one_outcome_moves_the_key(self):
        outcomes = self.outcomes.copy()
        outcomes.iloc[10] = 1 - outcomes.iloc[10]
        self.assertNotEqual(self.key, fit_pool.fit_key(self.features, outcomes, self.base))

    def test_one_distance_moves_the_key(self):
        features = self.features.copy()
        features.iloc[10, features.columns.get_loc("distance_outside_zone")] += 1e-12
        self.assertNotEqual(self.key, fit_pool.fit_key(features, self.outcomes, self.base))

    def test_the_settings_move_the_key(self):
        settings = dict(self.base, penalty=self.base["penalty"] * 2)
        self.assertNotEqual(self.key, fit_pool.fit_key(self.features, self.outcomes, settings))

    def test_a_column_name_moves_the_key(self):
        features = self.features.rename(columns={"count_0_1": "count_x"})
        self.assertNotEqual(self.key, fit_pool.fit_key(features, self.outcomes, self.base))

    def test_the_model_code_moves_the_key(self):
        with mock.patch.object(Path, "read_bytes", return_value=b"other code"):
            self.assertNotEqual(
                self.key, fit_pool.fit_key(self.features, self.outcomes, self.base))

    def test_a_text_column_is_refused(self):
        features = self.features.assign(note="x")
        with self.assertRaises(TypeError):
            fit_pool.fit_key(features, self.outcomes, self.base)


class TestSettings(FitPoolCase):

    def test_worker_count(self):
        self.settings(CHASEPLUS_FIT_WORKERS="3")
        self.assertEqual(fit_pool.worker_count(), 3)
        self.settings(CHASEPLUS_FIT_WORKERS="0")
        self.assertEqual(fit_pool.worker_count(), 1)
        self.settings(CHASEPLUS_FIT_WORKERS="")
        self.assertEqual(fit_pool.worker_count(), os.cpu_count() or 1)

    def test_cache_off_writes_nothing(self):
        self.settings(CHASEPLUS_FIT_WORKERS="1", CHASEPLUS_FIT_CACHE="0")
        with mock.patch.object(fit_pool, "fit_parts", side_effect=stand_in_fit):
            fit_pool.fit_all(jobs(seeds=(8,)))
        self.assertFalse(self.cache.exists())


if __name__ == "__main__":
    unittest.main()
