"""
The 2026-12-22 evaluation (README.md beside this file): five shrinkage
targets for xChase+ and Chase+ beside today's, scored by step 27's own
harness (split halves, two thirds, three quarters, halves by date, next
season, calibration at four places, the A1/A2/A3 rule set on 2021-2026).

Run from the repository root, after steps 01-05 (step 04 and 05 with
--expected-contact for xChase+), about three minutes:

    python results/xchase/evaluation/2026-12-22/shrinkage_targets.py --expected-contact --out <folder>
    python results/xchase/evaluation/2026-12-22/shrinkage_targets.py --out <folder>

Step 27 is imported, not edited. Its estimator function gets the new rows,
and its four callers get the fit sample's chase rate and the hitter's
previous season (chase rate and raw runs saved) passed in: the source of
each caller is rewritten by one exact string replacement, checked to
happen once. Every call stops if the intercept-only line is not today's
number, or if the line prior with no covariates is not step 04's two-part
number. Nothing under results/ is written; the CSVs and step 27's report
with the new rows go to --out.
"""

import argparse
import importlib.util
import inspect
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT = Path.cwd()
sys.path.insert(0, str(PROJECT / "scripts"))

spec = importlib.util.spec_from_file_location("step27", PROJECT / "scripts" / "27_check_shrinkage.py")
s27 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s27)
cm = s27.cm

ORIGINAL_SHRINK_EVERY_WAY = s27.shrink_every_way

NEW_METHODS = {
    "cr_line": "Target a line on this sample's chase rate",
    "cr_line_re": "Target a line on this sample's chase rate, random-effects weights",
    "prev_cr_line": "Target a line on last season's chase rate",
    "two_part_prev_cr": "Two-part, prior means on a line in last season's chase rate",
    "prev_runs_line": "Target a line on last season's runs saved",
}


def _line_mean(parts, precisions, X):
    """The coefficients B (p, k) that maximise the likelihood for a given
    prior covariance: generalised least squares with each hitter's
    precision (prior + sampling_i)^-1. With X a column of ones this is
    cm._prior_mean."""

    n, k = parts.shape
    p = X.shape[1]
    # sum_i kron(P_i, x_i x_i') vec(B) = vec(sum_i x_i (P_i y_i)'), column-major vec
    lhs = np.einsum("nab,ni,nj->aibj", precisions, X, X).reshape(k * p, k * p)
    rhs = np.einsum("ni,nab,nb->ai", X, precisions, parts).reshape(k * p)
    return np.linalg.solve(lhs, rhs).reshape(k, p).T


def fit_line_prior(parts, sampling, X, iterations):
    """
    The two-part prior with its mean on a line in the covariates X
    (hitters, p): parts_i ~ N(B'x_i, prior + sampling_i). The same EM as
    cm.fit_component_prior, step for step (the mean is the maximum-
    likelihood mean for the current covariance, then one covariance
    update), so with X a column of ones it is that function. Returns the
    coefficients (p, k) and the prior covariance (k, k).
    """

    parts = np.asarray(parts, dtype=float)
    sampling = np.asarray(sampling, dtype=float)
    k = parts.shape[1]
    prior = cm._nearest_positive_definite(
        np.cov(parts.T).reshape(k, k) - sampling.mean(axis=0)
    )

    for _ in range(iterations):
        precisions = np.linalg.inv(prior[None] + sampling)
        mean = X @ _line_mean(parts, precisions, X)
        weights = np.einsum("ij,njk->nik", prior, precisions)
        posterior = mean + np.einsum("nij,nj->ni", weights, parts - mean)
        posterior_covariance = prior[None] - np.einsum("nij,jk->nik", weights, prior)
        away = posterior - mean
        prior = cm._nearest_positive_definite(
            (posterior_covariance + np.einsum("ni,nj->nij", away, away)).mean(axis=0)
        )

    B = _line_mean(parts, np.linalg.inv(prior[None] + sampling), X)
    return B, prior

# A previous season counts when the hitter saw at least this many pitches
# out of the zone in it (the qualifying floor is 600).
PREVIOUS_SEASON_MINIMUM_PITCHES = 300


def previous_chase_rate(data, batters, season):
    """Each hitter's full-season chase rate the season before (percent)
    and his raw runs saved per 600 PA that season, as two columns, NaN where he saw fewer than PREVIOUS_SEASON_MINIMUM_PITCHES or is not
    in the pitch file that season."""

    full = getattr(data, "_full_for_previous", None)
    if full is None:
        full = data.statistics()
        data._full_for_previous = full
    group = data.group_of(np.asarray(batters), season - 1)
    at = np.where(group >= 0, group, 0)
    ok = (group >= 0) & (full["pitches"][at] >= PREVIOUS_SEASON_MINIMUM_PITCHES)
    return np.column_stack([
        np.where(ok, full["chase_rate"][at], np.nan),
        np.where(ok, full["parts"][at].sum(axis=1), np.nan),
    ])


def meta_regression(effects, variances, covariates):
    """
    DerSimonian-Laird for a meta-regression: the residual between-hitter
    variance tau^2 after a weighted line on the covariates, by the method
    of moments (fixed-effect weights 1/v). With an intercept alone this is
    exactly cm.estimate_between_hitter_variance.

    Returns tau^2 (floored at 0), the fixed-effect coefficients and the
    random-effects coefficients (weights 1/(v + tau^2)).
    """

    y = np.asarray(effects, dtype=float)
    v = np.asarray(variances, dtype=float)
    X = np.column_stack([np.ones(len(y))] + [np.asarray(c, dtype=float) for c in covariates])
    k, p = X.shape

    w = 1.0 / v
    XtWX = X.T @ (X * w[:, None])
    beta_fe = np.linalg.solve(XtWX, X.T @ (w * y))
    residual = y - X @ beta_fe
    q = float(np.sum(w * residual ** 2))
    trace = float(w.sum() - np.trace(np.linalg.solve(XtWX, X.T @ (X * (w ** 2)[:, None]))))
    tau_squared = max((q - (k - p)) / trace, 0.0)

    w_re = 1.0 / (v + tau_squared)
    beta_re = np.linalg.solve(X.T @ (X * w_re[:, None]), X.T @ (w_re * y))

    return tau_squared, beta_fe, beta_re, X


def shrink_every_way(parts, covariance, iterations=cm.SHRINKAGE_EM_ITERATIONS,
                     joint=("joint_count", "two_part", "count_x_mechanism"), chase_rate=None,
                     prior_chase_rate=None):

    estimates, details = ORIGINAL_SHRINK_EVERY_WAY(parts, covariance, iterations=iterations, joint=joint)

    if chase_rate is None:
        raise SystemExit("an estimator call came without the chase rate")

    total = parts.sum(axis=1)
    variance = covariance.sum(axis=(1, 2))

    # The intercept-only meta-regression must be today's number exactly.
    tau0, beta0, _, X0 = meta_regression(total, variance, [])
    check = total - variance / (variance + tau0) * (total - X0 @ beta0) if tau0 > 0 else X0 @ beta0
    gap = float(np.abs(check - estimates["total"].to_numpy()).max())
    if gap > 1e-9:
        raise SystemExit(f"the intercept-only meta-regression is not today's number ({gap:.2g})")

    tau_squared, beta_fe, beta_re, X = meta_regression(total, variance, [chase_rate])
    factor = variance / (variance + tau_squared) if tau_squared > 0 else np.ones_like(variance)

    estimates["cr_line"] = total - factor * (total - X @ beta_fe)
    estimates["cr_line_re"] = total - factor * (total - X @ beta_re)

    for name in ("cr_line", "cr_line_re"):
        details["posterior_variance"][name] = variance * (1 - factor)

    # Last season's chase rate: its noise is not this season's. Hitters
    # without one get the mean of those with one and a level of their own.
    if prior_chase_rate is None:
        raise SystemExit("an estimator call came without last season's chase rate")
    previous_runs = prior_chase_rate[:, 1]
    prior_chase_rate = prior_chase_rate[:, 0]
    known = np.isfinite(prior_chase_rate)
    if known.sum() >= 30 and (~known).sum() >= 1:
        filled = np.where(known, prior_chase_rate, prior_chase_rate[known].mean())
        covariates = [filled, (~known).astype(float)]
    elif known.sum() >= 30:
        covariates = [prior_chase_rate]
    else:
        covariates = []
    tau_p, beta_p, _, Xp = meta_regression(total, variance, covariates)
    factor_p = variance / (variance + tau_p) if tau_p > 0 else np.ones_like(variance)
    estimates["prev_cr_line"] = total - factor_p * (total - Xp @ beta_p)
    details["posterior_variance"]["prev_cr_line"] = variance * (1 - factor_p)

    # The same with last season's raw runs saved in place of its chase rate.
    if len(covariates) == 2:
        runs_covariates = [np.where(known, previous_runs, previous_runs[known].mean()), covariates[1]]
    elif len(covariates) == 1:
        runs_covariates = [previous_runs]
    else:
        runs_covariates = []
    tau_r, beta_r, _, Xr = meta_regression(total, variance, runs_covariates)
    factor_r = variance / (variance + tau_r) if tau_r > 0 else np.ones_like(variance)
    estimates["prev_runs_line"] = total - factor_r * (total - Xr @ beta_r)
    details["posterior_variance"]["prev_runs_line"] = variance * (1 - factor_r)

    # The two-part number with its prior means on the same line: the
    # covariance from the EM with the line free, the means on the plain
    # (unweighted least squares) line of the raw parts, as step 04's
    # two-part number uses the plain means. With no covariates this is
    # step 04's two-part number (checked below).
    by_mechanism = parts @ s27.MECHANISM.T
    mechanism_covariance = np.einsum("ai,nij,bj->nab", s27.MECHANISM, covariance, s27.MECHANISM)
    Xc = Xp
    _, line_prior = fit_line_prior(by_mechanism, mechanism_covariance, Xc, iterations)
    plain_line = Xc @ np.linalg.lstsq(Xc, by_mechanism, rcond=None)[0]
    posterior, posterior_covariance, _ = cm.shrink_components(
        by_mechanism, mechanism_covariance, plain_line, line_prior
    )
    estimates["two_part_prev_cr"] = posterior.sum(axis=1)
    details["posterior_variance"]["two_part_prev_cr"] = posterior_covariance.sum(axis=(1, 2))

    if Xc.shape[1] == 1 and "two_part" in estimates:
        gap = float(np.abs(estimates["two_part_prev_cr"] - estimates["two_part"]).max())
        if gap > 1e-9:
            raise SystemExit(f"the line prior with no covariates is not step 04's two-part number ({gap:.2g})")

    details.setdefault("cr_line_fit", []).append({
        "tau_squared": tau_squared, "tau_squared_today": tau0,
        "beta_fe": beta_fe.tolist(), "beta_re": beta_re.tolist(), "hitters": len(total),
        "tau_squared_previous": tau_p, "beta_previous": beta_p.tolist(), "with_previous": int(known.sum()),
    })

    return estimates, details


def _previous_for_rows(data, keep):
    """last season's chase rate for every kept hitter-season, in row order"""
    out = np.full((int(keep.sum()), 2), np.nan)
    seasons = data.season[keep]
    batters = np.asarray(data.batter[keep])
    for y in np.unique(seasons):
        out[seasons == y] = previous_chase_rate(data, batters[seasons == y], y)
    return out


def rewrite(function, old, new):
    """Rebuild one of step 27's functions with `old` replaced by `new`
    (exactly once), in step 27's namespace."""

    source = inspect.getsource(function)
    if source.count(old) != 1:
        raise SystemExit(f"{function.__name__}: expected one '{old}', found {source.count(old)}")
    namespace = s27.__dict__
    exec(compile(source.replace(old, new), f"<patched {function.__name__}>", "exec"), namespace)
    return namespace[function.__name__]


def patch():
    s27.METHODS.update(NEW_METHODS)
    s27.previous_chase_rate = previous_chase_rate
    s27._previous_for_rows = _previous_for_rows
    s27.shrink_every_way = shrink_every_way

    s27.fold_rows = rewrite(
        s27.fold_rows,
        'shrink_every_way(fit["parts"][keep], fit["covariance"][keep])',
        'shrink_every_way(fit["parts"][keep], fit["covariance"][keep], chase_rate=fit["chase_rate"][keep], '
        'prior_chase_rate=previous_chase_rate(data, data.batter[keep], season))',
    )
    s27.full_season_fits = rewrite(
        s27.full_season_fits,
        'shrink_every_way(full["parts"][keep], full["covariance"][keep])',
        'shrink_every_way(full["parts"][keep], full["covariance"][keep], chase_rate=full["chase_rate"][keep], '
        'prior_chase_rate=previous_chase_rate(data, data.batter[keep], season))',
    )
    s27.season_inputs = rewrite(
        s27.season_inputs,
        '"points_per_run": data.points_per_run[keep],',
        '"points_per_run": data.points_per_run[keep], "chase_rate": full["chase_rate"][keep], '
        '"prior_chase_rate": _previous_for_rows(data, keep),',
    )
    s27.refit_levels = rewrite(
        s27.refit_levels,
        'iterations=iterations, joint=LEVEL_REFIT_JOINT,',
        'iterations=iterations, joint=LEVEL_REFIT_JOINT, chase_rate=inputs["chase_rate"][mine], '
        'prior_chase_rate=inputs["prior_chase_rate"][mine],',
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-contact", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--level-resamples", type=int, default=s27.LEVEL_REFIT_RESAMPLES)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    patch()
    started = time.time()
    pitches, appearances, board, offense, _ = s27.load(PROJECT, args.expected_contact)
    out = s27.run(pitches, appearances, board, offense, level_resamples=args.level_resamples)
    print(f"ran in {time.time() - started:.0f} s; reproduction {out['reproduction']}")

    tag = "xchase" if args.expected_contact else "chase"
    out["summary"].to_csv(args.out / f"{tag}_summary.csv", index=False)
    out["rule"].to_csv(args.out / f"{tag}_rule.csv", index=False)
    out["ends"].to_csv(args.out / f"{tag}_ends.csv", index=False)
    out["level"].to_csv(args.out / f"{tag}_level.csv", index=True)
    out["described"].to_csv(args.out / f"{tag}_described.csv", index=False)
    out["one_pair"].to_csv(args.out / f"{tag}_one_pair.csv", index=False)

    # Step 27's 2027 fold, read for every row, the new ones included. It
    # says "waiting for 2027" until that season is finished; README.md's
    # "The 2027 test" says which row it decides for and what follows.
    print(f"{s27.OUT_OF_SAMPLE_SCORE_SEASON} fold: {out['fold_status']}")
    if not out["fold_rule"].empty:
        out["fold_summary"].to_csv(args.out / f"{tag}_fold_summary.csv", index=False)
        out["fold_rule"].to_csv(args.out / f"{tag}_fold_reading.csv", index=False)
        print(out["fold_rule"][["method", "verdict", "decided_by"]].to_string(index=False))

    # The report step 27 writes, with the new rows, into the scratch folder.
    try:
        s27.write_report(
            args.out / f"{tag}_report.md", "xChase+" if args.expected_contact else "Chase+",
            out["summary"], out["rule"], out["ends"], out["described"], out["level"],
            out["reproduction"], out["fold_status"], out["fold_summary"], out["fold_rule"],
            out["seasons"], out["one_pair"],
        )
    except BaseException as error:  # a wording guard may stop on the new rows
        print(f"step 27's report writer stopped: {error!r}")

    rule = out["rule"].set_index("method")
    print(rule[["gate_a1", "gate_a2", "gate_a3", "verdict", "decided_by"]].to_string())


if __name__ == "__main__":
    main()
