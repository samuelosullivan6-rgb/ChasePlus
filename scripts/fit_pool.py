"""
Fits of the called-strike model, run side by side and kept on disk.

Step 04 fits MonotoneCalledStrikeModel 36 times a run: once per season,
then on each of five folds a season for the out-of-fold check. Each fit
is L-BFGS-B from a cold start, about 2,000 iterations and half a minute
on a season's quarter-million takes, and the fits ran one after another
on one core. The --expected-contact run then fit the same 36 again: the
takes, and so the called-strike model, do not depend on how a chase put
in play is priced. Those fits were nine tenths of step 04's time.

fit_all() runs the fits in worker processes (joblib's loky backend, which
does not rerun the calling script in its workers) and keeps each fitted
model under data/cache/called_strike_fits/, named by a hash of all the
fit depends on: the model's code (chase_model.py and this file), its
settings, the exact input columns and outcomes, and the versions of
Python, numpy, scipy and scikit-learn and the platform. A fit is read
back only on an exact match.

Neither changes a bit of any fit: a worker runs the same code on the
same arrays as this process would, and a fit read back is the float64
coefficients the solver returned. tests/test_fit_pool.py holds both to
that, and the leaderboards, pitch tables and checks step 04 writes were
compared byte for byte with and without it.

CHASEPLUS_FIT_WORKERS sets the number of worker processes (default: one
per core; 1 fits here, one after another, as before). CHASEPLUS_FIT_CACHE=0
neither reads nor writes the folder. Deleting the folder is always safe:
the next run fits again.
"""

import hashlib
import os
import platform
import sys
from pathlib import Path

import numpy as np
import scipy
import sklearn

from chase_model import CALLED_STRIKE_PENALTY, new_called_strike_model

SCRIPTS_DIR = Path(__file__).resolve().parent

CACHE_DIR = SCRIPTS_DIR.parent / "data" / "cache" / "called_strike_fits"

# The code a fit depends on. An edit to either file is a new fit.
MODEL_CODE = [SCRIPTS_DIR / "chase_model.py", Path(__file__).resolve()]


def worker_count():
    """CHASEPLUS_FIT_WORKERS, or one worker per core."""

    setting = os.environ.get("CHASEPLUS_FIT_WORKERS", "").strip()

    if setting:
        return max(1, int(setting))

    return os.cpu_count() or 1


def cache_on():
    """False when CHASEPLUS_FIT_CACHE is 0."""

    return os.environ.get("CHASEPLUS_FIT_CACHE", "1").strip() != "0"


def fit_key(features, outcomes, settings):
    """
    Hash of everything a fit depends on: the model code, the library
    versions, the model's settings, and every input column (name, type
    and values) and outcome.
    """

    digest = hashlib.sha256()

    def add(part):
        digest.update(part if isinstance(part, bytes) else str(part).encode())
        digest.update(b"\0")

    for path in MODEL_CODE:
        add(path.name)
        add(path.read_bytes())

    for part in (
        sys.version, np.__version__, scipy.__version__, sklearn.__version__,
        sys.platform, platform.machine(), sorted(settings.items()),
    ):
        add(part)

    add(len(features))

    for column in features.columns:

        values = features[column].to_numpy()

        if values.dtype.kind not in "biuf":
            raise TypeError(
                f"Column {column!r} is {values.dtype}; a fit is cached only "
                "on numeric columns."
            )

        add(column)
        add(values.dtype)
        add(np.ascontiguousarray(values).tobytes())

    add(np.ascontiguousarray(np.asarray(outcomes, dtype=float)).tobytes())

    return digest.hexdigest()


def fit_parts(features, outcomes, settings):
    """One fit, as plain values a worker can send back."""

    model = new_called_strike_model(**settings).fit(features, outcomes)

    return (
        model.coef_,
        list(model.feature_names_),
        bool(model.converged_),
        int(model.n_iter_),
    )


def model_from(parts, settings):
    """A fitted model from fit_parts' values."""

    coefficients, names, converged, iterations = parts

    model = new_called_strike_model(**settings)
    model.coef_ = np.asarray(coefficients, dtype=float)
    model.feature_names_ = list(names)
    model.converged_ = bool(converged)
    model.n_iter_ = int(iterations)

    return model


def cache_path(key):

    return CACHE_DIR / f"{key}.npz"


def read_cached(key):
    """fit_parts' values for this key, or None."""

    path = cache_path(key)

    if not path.exists():
        return None

    with np.load(path, allow_pickle=False) as saved:
        return (
            saved["coefficients"].copy(),
            [str(name) for name in saved["names"]],
            bool(saved["converged"]),
            int(saved["iterations"]),
        )


def write_cached(key, parts):
    """Save fit_parts' values under this key, whole or not at all."""

    coefficients, names, converged, iterations = parts

    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    path = cache_path(key)
    partial = path.with_name(f"{path.stem}.{os.getpid()}.partial.npz")

    np.savez(
        partial,
        coefficients=np.asarray(coefficients, dtype=float),
        names=np.asarray(names, dtype=str),
        converged=np.asarray(converged),
        iterations=np.asarray(iterations),
    )
    os.replace(partial, path)


def fit_all(jobs, knots=None, penalty=CALLED_STRIKE_PENALTY, cache=True):
    """
    Fit new_called_strike_model(knots, penalty) on each (features,
    outcomes) pair and return the fitted models in the same order: each
    read from the cache when it holds that exact fit, the rest fit in
    worker processes. cache=False neither reads nor writes the folder.
    """

    settings = new_called_strike_model(knots=knots, penalty=penalty).get_params()

    keys = [
        fit_key(features, outcomes, settings) if cache and cache_on() else None
        for features, outcomes in jobs
    ]

    found = [read_cached(key) if key else None for key in keys]
    missing = [index for index, parts in enumerate(found) if parts is None]

    workers = min(worker_count(), len(missing))

    if workers <= 1:
        fitted = [fit_parts(*jobs[index], settings) for index in missing]
    else:
        from joblib import Parallel, delayed

        fitted = Parallel(n_jobs=workers, backend="loky")(
            delayed(fit_parts)(*jobs[index], settings) for index in missing
        )

    for index, parts in zip(missing, fitted):

        found[index] = parts

        if keys[index]:
            write_cached(keys[index], parts)

    return [model_from(parts, settings) for parts in found]
