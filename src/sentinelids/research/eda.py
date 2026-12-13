"""Block 14.7. Descriptive, training-only SentinelIDS research.

Call analyze_training(root) for aggregates in memory or run_eda(root) for a
new local run. Execute with python -m sentinelids.research.eda. The caller
supplies a trusted, stable project root and protects the local baseline.
Never infer a transformation, feature policy or causal effect from these tables.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import platform
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from importlib.metadata import version
from itertools import combinations
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd

from . import dataset

# Compatibility boundary for the supplied Block 13 module. It exposes no
# public schema constants. Its fixed-path reader and strict record iterator
# have no partition discovery logic. Never use its whole-inventory verifier.
_TRAINING = dataset._FILES["training"]
_MANIFEST = dataset._MANIFEST
_ROWS = dataset._EXPECTED_ROWS["training"]
_COLUMNS = dataset._COLUMNS
_FEATURES = dataset._PREDICTORS
_CATS = tuple(c for c in _FEATURES if c in dataset._CATEGORICAL)
_NUM = tuple(c for c in _FEATURES if c not in _CATS)
_MAX_BYTES = 128 * 1024**2
_THRESHOLDS = (0.70, 0.90, 0.95, 0.99)
_QUANTILES = {"p01": 0.01, "q1": 0.25, "median": 0.50, "q3": 0.75, "p99": 0.99}
_FENCE = 1.5
_DOMINANCE = 99
_RARE = (10, 100)
_HIST = ("dur", "spkts", "sbytes", "dbytes", "rate", "tcprtt")
_BINS = 32
_DPI = 320


class EDAError(Exception):
    """A safe failure. No completed result should be inferred."""


@dataclass(frozen=True, slots=True)
class EDAResult:
    """Only aggregate tables (keyed by CSV stem) and JSON-ready metadata."""

    tables: dict[str, pd.DataFrame]
    summary: dict


def _read(root: Path, role: str, path: str, limit: int) -> bytes:
    with dataset._open_file(root, role, path) as stream:
        info = os.fstat(stream.fileno())
        if info.st_nlink > 1:
            raise EDAError(f"{role}: hard links are not accepted.")
        if info.st_size > limit:
            raise EDAError(f"{role}: input exceeds its byte limit.")
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise EDAError(f"{role}: input exceeds its byte limit.")
        return data


def _snapshot(root: Path, pin: str | None) -> tuple[bytes, str]:
    """Verify just the training entry. No manifest path is opened as input."""
    manifest = _read(root, "manifest", _MANIFEST, dataset._MANIFEST_LIMIT)
    if pin is not None and (
        not isinstance(pin, str)
        or not dataset._SHA256.fullmatch(pin)
        or hashlib.sha256(manifest).hexdigest() != pin.lower()
    ):
        raise EDAError("Manifest failed the independent SHA-256 check.")
    records = dataset._csv_rows(
        io.BytesIO(manifest), "manifest", dataset._MANIFEST_HEADER
    )
    match = None
    for name, size, algorithm, digest, stamp in records:
        key = name.replace("\\", "/").removeprefix("./")
        if key.casefold() != _TRAINING.casefold():
            continue
        if match is not None or key != _TRAINING:
            raise EDAError("Ambiguous or noncanonical training manifest entry.")
        if (
            not re.fullmatch(r"[1-9][0-9]{0,18}", size)
            or algorithm.upper() not in {"SHA256", "SHA-256"}
            or not dataset._SHA256.fullmatch(digest)
            or not dataset._UTC.fullmatch(stamp)
        ):
            raise EDAError("Malformed training manifest entry.")
        try:
            datetime.fromisoformat(stamp)
        except ValueError:
            raise EDAError("Invalid training manifest timestamp.") from None
        match = int(size), digest.lower()
    if match is None:
        raise EDAError("Training manifest entry missing.")
    raw = _read(root, "training", _TRAINING, _MAX_BYTES)
    actual = hashlib.sha256(raw).hexdigest()
    if (len(raw), actual) != match:
        raise EDAError("Training byte count or SHA-256 mismatch.")
    return raw, actual


def _parse(raw: bytes) -> pd.DataFrame:
    """Check lexical types before Pandas can infer, rename or coerce them."""
    dataset._check_policy()
    if _CATS != ("proto", "service", "state") or len(_NUM) != 39:
        raise EDAError("Incompatible training schema.")
    numbers = [(_COLUMNS.index(c), c) for c in _NUM]
    categories = [(_COLUMNS.index(c), c) for c in (*_CATS, "attack_cat")]
    count = 0
    for count, row in enumerate(
        dataset._csv_rows(io.BytesIO(raw), "training", _COLUMNS), 1
    ):
        if count > _ROWS:
            raise EDAError("Too many training records.")
        if row[-1] not in {"0", "1"}:
            raise EDAError("Invalid binary training label.")
        for i, name in categories:
            value = row[i]
            if (
                not value.strip()
                or not value.isprintable()
                or (value != "-" and value.lstrip().startswith(("=", "+", "-", "@")))
            ):
                raise EDAError(f"Blank or unsafe category in {name}.")
        for i, name in numbers:
            if not dataset._NUMBER.fullmatch(row[i]):
                raise EDAError(f"Invalid decimal in {name}.")
    if count != _ROWS:
        raise EDAError(f"Expected {_ROWS} training records.")
    try:
        frame = pd.read_csv(
            io.BytesIO(raw),
            encoding="utf-8-sig",
            keep_default_na=False,
            dtype=dict.fromkeys((*_CATS, "attack_cat", "id"), str),
            low_memory=False,
        )
    except (ValueError, OverflowError, TypeError):
        raise EDAError("Training CSV conversion failed.") from None
    if tuple(frame.columns) != _COLUMNS or frame.shape != (_ROWS, 45):
        raise EDAError("Unexpected parsed training schema.")
    if set(frame["label"].unique()) != {0, 1}:
        raise EDAError("Both training classes are required.")
    for name in _NUM:
        col = frame[name]
        if not pd.api.types.is_numeric_dtype(col) or not np.isfinite(col).all():
            raise EDAError(f"Non-numeric or non-finite values in {name}.")
    return frame


def _frequencies(column: pd.Series) -> pd.DataFrame:
    """Descending frequency, then ascending value for reproducible ties."""
    counts = column.value_counts(sort=False).rename("count").reset_index()
    counts["pct"] = 100 * counts["count"] / len(column)
    return counts.sort_values(
        ["count", column.name], ascending=[False, True], ignore_index=True
    )


def _profiles(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name in _FEATURES:
        col = frame[name]
        categorical = name in _CATS
        counts = col.value_counts(sort=False)
        top = int(counts.max())
        modes = counts[counts == top].index
        rows.append({
            "feature": name,
            "dtype": "categorical" if categorical else str(col.dtype),
            "missing": int(col.isna().sum()),
            "blank": int(col.str.strip().eq("").sum()) if categorical else 0,
            "cardinality": len(counts),
            "dominant_value": min(modes),
            "mode_ties": len(modes),
            "dominant_count": top,
            "dominant_pct": 100 * top / len(col),
            "constant": len(counts) == 1,
            "near_constant": len(counts) > 1 and 100 * top >= _DOMINANCE * len(col),
        })
    return pd.DataFrame(rows)


def _categories(
    frame: pd.DataFrame, profiles: pd.DataFrame, totals: pd.Series
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Reconcile all observed categories with both binary margins."""
    distributions, crosses, summary = [], [], {}
    for name in _CATS:
        freq = _frequencies(frame[name]).rename(columns={name: "category"})
        freq.insert(0, "feature", name)
        cross = pd.crosstab(frame[name], frame["label"]).reindex(
            index=freq["category"].tolist(), columns=[0, 1], fill_value=0
        )
        counts = freq["count"]
        if (
            len(freq) != profiles.at[name, "cardinality"]
            or counts.sum() != len(frame)
            or not np.array_equal(cross.sum(axis=1), counts)
            or not np.array_equal(cross.sum(axis=0), totals)
        ):
            raise EDAError(f"Unreconciled category or class totals for {name}.")
        breakdown = freq[["feature", "category"]].copy()
        breakdown[["normal", "attack"]] = cross.to_numpy()
        breakdown["total"] = counts
        breakdown["attack_pct"] = 100 * breakdown["attack"] / counts
        stats = {"cardinality": len(freq), "singletons": int(counts.eq(1).sum())}
        for cutoff in _RARE:
            mask = counts.lt(cutoff)
            freq[f"lt_{cutoff}"] = mask
            stats[f"categories_lt_{cutoff}"] = int(mask.sum())
            stats[f"rows_lt_{cutoff}"] = int(counts[mask].sum())
        summary[name] = stats
        distributions.append(freq)
        crosses.append(breakdown)
    return (
        pd.concat(distributions, ignore_index=True),
        pd.concat(crosses, ignore_index=True),
        summary,
    )


def _skew_class(value: float) -> str:
    if not math.isfinite(value):
        return "undefined"
    if abs(value) <= 0.5:
        return "approximately_symmetric"
    return "moderate" if abs(value) <= 1 else "high"


def _numerical(
    x: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Describe original values. Exclude zero IQR from both tails."""
    stats, shapes, screens = [], [], []
    for name, col in x.items():
        n = len(col)
        values = col.quantile(list(_QUANTILES.values()), interpolation="linear")
        quantiles = dict(zip(_QUANTILES, values, strict=True))
        q1, q3 = quantiles["q1"], quantiles["q3"]
        iqr = q3 - q1
        lo, hi = col.min().item(), col.max().item()
        zeros, negatives = int(col.eq(0).sum()), int(col.lt(0).sum())
        stats.append({
            "feature": name, "count": n, "min": lo, "mean": col.mean(),
            "std": col.std(ddof=1), **quantiles, "max": hi, "range": hi - lo,
            "iqr": iqr, "negative_count": negatives,
            "negative_pct": 100 * negatives / n,
            "nonfinite_count": int((~np.isfinite(col)).sum()),
        })
        skew = col.skew() if lo != hi and n >= 3 else np.nan
        kurt = col.kurt() if lo != hi and n >= 4 else np.nan
        shapes.append({
            "feature": name, "skewness": skew, "abs_skewness": abs(skew),
            "skew_class": _skew_class(skew), "excess_kurtosis": kurt,
            "moment_status": (
                "constant" if lo == hi else "insufficient_n" if n < 4 else "defined"
            ),
            "zero_count": zeros, "zero_pct": 100 * zeros / n,
        })
        screen = {
            "feature": name, "q1": q1, "q3": q3, "iqr": iqr, "status": "ZERO_IQR",
            "lower": None, "upper": None, "lower_count": None, "upper_count": None,
            "flagged_count": None, "flagged_pct": None,
        }
        if iqr > 0:
            lower, upper = q1 - _FENCE * iqr, q3 + _FENCE * iqr
            below, above = int(col.lt(lower).sum()), int(col.gt(upper).sum())
            screen.update(
                status="SCREENED", lower=lower, upper=upper,
                lower_count=below, upper_count=above, flagged_count=below + above,
                flagged_pct=100 * (below + above) / n,
            )
        screens.append(screen)
    screen_table = pd.DataFrame(screens)
    for c in ("lower_count", "upper_count", "flagged_count"):
        screen_table[c] = screen_table[c].astype("Int64")
    return pd.DataFrame(stats), pd.DataFrame(shapes), screen_table


def _correlations(
    x: pd.DataFrame, y: pd.Series, constants: list[str]
) -> tuple[dict[str, pd.DataFrame], dict]:
    """Only the 39 predictors enter pair counts. The target has its own table."""
    tables, thresholds = {}, {}
    target = pd.DataFrame({"feature": _NUM})
    pairs = pd.DataFrame(combinations(_NUM, 2), columns=["feature_a", "feature_b"])
    matches = [int(x[a].eq(x[b]).sum()) for a, b in combinations(_NUM, 2)]
    pairs["equal_rows"] = matches
    pairs["identical"] = pairs["equal_rows"].eq(len(x))
    pairs["status"] = np.where(
        pairs.feature_a.isin(constants) | pairs.feature_b.isin(constants),
        "constant", "defined",
    )
    target["status"] = np.where(target.feature.isin(constants), "constant", "defined")
    for method in ("pearson", "spearman"):
        # Including y in the correlation calculation gives the same tied-rank
        # definition without requiring a separate SciPy API for corrwith.
        matrix = x.assign(label=y).corr(method=method)
        if constants:
            matrix.loc[constants, :] = np.nan
            matrix.loc[:, constants] = np.nan
        active = matrix.drop(index=constants, columns=constants).to_numpy()
        if not np.isfinite(active).all() or not np.allclose(active, active.T):
            raise EDAError(f"Invalid {method} matrix for varying features.")
        predictors = matrix.loc[list(_NUM), list(_NUM)]
        tables[f"{method}_correlation"] = predictors.rename_axis("feature").reset_index()
        target[method] = matrix["label"].iloc[:-1].to_numpy()
        target[f"abs_{method}"] = target[method].abs()
        pairs[method] = [matrix.at[a, b] for a, b in combinations(_NUM, 2)]
        absolute = pairs[method].abs()
        pairs[f"abs_{method}"] = absolute
        thresholds[method] = {
            f"{t:.2f}": int(absolute.ge(t).sum()) for t in _THRESHOLDS
        }
    tables["correlation_pairs"] = pairs
    tables["target_correlation"] = target
    return tables, thresholds


def _histograms(frame):
    """Aggregate only. The display coordinate is sign(x) * ln(1 + abs(x))."""
    result = {}
    for name in _HIST:
        values = frame[name].to_numpy(dtype=float)
        display = np.sign(values) * np.log1p(np.abs(values))
        left = min(0.0, float(display.min()))
        right = max(0.0, float(display.max()))
        counts, edges = np.histogram(
            display, bins=_BINS, range=(left, right if right > left else 1.0)
        )
        if counts.sum() != len(frame):
            raise EDAError("Histogram total mismatch.")
        result[name] = {"edges": edges.tolist(), "counts": counts.tolist()}
    return result


def _aggregate(frame: pd.DataFrame) -> EDAResult:
    """Pure descriptive analysis of validated training data."""
    n = len(frame)
    classes = _frequencies(frame["label"]).sort_values("label", ignore_index=True)
    classes.insert(1, "class_name", ["Normal", "Attack"])
    totals = classes["count"]
    attacks = _frequencies(frame["attack_cat"])
    if totals.sum() != n or attacks["count"].sum() != n:
        raise EDAError("Class or attack category totals do not reconcile.")
    profile = _profiles(frame)
    cat, cross, categories = _categories(frame, profile.set_index("feature"), totals)
    x = frame[list(_NUM)]
    stats, shape, screen = _numerical(x)
    constants = profile.loc[profile.constant, "feature"].tolist()
    tables, thresholds = _correlations(
        x, frame["label"], [c for c in constants if c in _NUM]
    )
    tables.update(
        class_distribution=classes,
        attack_category_distribution=attacks,
        feature_cardinality=profile,
        numerical_statistics=stats,
        categorical_distribution=cat,
        categorical_class_distribution=cross,
        distribution_shape=shape,
        iqr_screening=screen,
    )
    for table in tables.values():
        numbers = table.select_dtypes(include="number")
        if np.isinf(numbers.to_numpy(dtype=float, na_value=np.nan)).any():
            raise EDAError("Numerical overflow in aggregate statistics.")
    if stats.isna().any().any() or shape.loc[
        shape.moment_status.eq("defined"), ["skewness", "excess_kurtosis"]
    ].isna().any().any():
        raise EDAError("Unexpected undefined numerical statistic.")
    dash = int(frame["service"].eq("-").sum())
    pairs = tables["correlation_pairs"]
    excluded = screen.status.eq("ZERO_IQR")
    summary = {
        "training_rows": n,
        "training_columns": len(frame.columns),
        "predictors": len(profile),
        "numerical": len(stats),
        "categorical": len(categories),
        "integer": sum(pd.api.types.is_integer_dtype(t) for t in x.dtypes),
        "floating": sum(pd.api.types.is_float_dtype(t) for t in x.dtypes),
        "normal": int(totals.iloc[0]), "attack": int(totals.iloc[1]),
        "imbalance_ratio": float(totals.max() / totals.min()),
        "majority_accuracy_pct": float(100 * totals.max() / n),
        "missing": int(profile.missing.sum()), "blank": int(profile.blank.sum()),
        "constant_features": constants,
        "near_constant_features": profile.loc[
            profile.near_constant, "feature"
        ].tolist(),
        "negative_values": int(stats.negative_count.sum()),
        "nonfinite_values": int(stats.nonfinite_count.sum()),
        "service_dash": dash, "service_dash_pct": 100 * dash / n,
        "categories": categories, "category_count": len(cat),
        "theoretical_one_hot_width": len(stats) + len(cat),
        "pairs": len(pairs), "absolute_at_least": thresholds,
        "undefined_pairs": int(pairs.status.ne("defined").sum()),
        "identical_pairs": pairs.loc[
            pairs.identical, ["feature_a", "feature_b"]
        ].values.tolist(),
        "skew_counts": {
            k: int(shape.skew_class.eq(k).sum())
            for k in ("approximately_symmetric", "moderate", "high", "undefined")
        },
        "zero_iqr": screen.loc[excluded, "feature"].tolist(),
        "screened": int((~excluded).sum()),
        "with_flags": int(screen.flagged_count.gt(0).sum()),
        "histograms": _histograms(frame),
    }
    return EDAResult(tables, summary)


def analyze_training(
    project_root: str | Path = ".", *, approved_manifest_sha256: str | None = None,
    synthetic: bool = False,
) -> EDAResult:
    """Verify a snapshot and return aggregates without writing any results.

    The optional pin must come from a trusted independent source. Mark all
    synthetic fixtures explicitly. This marker never relaxes input validation.
    """
    try:
        raw, digest = _snapshot(Path(project_root), approved_manifest_sha256)
        frame = _parse(raw)
    except dataset.VerificationError as exc:
        raise EDAError(str(exc)) from None
    except OSError:
        raise EDAError("Unable to read required local inputs.") from None
    size = len(raw)
    del raw
    try:
        result = _aggregate(frame)
    except (ValueError, ArithmeticError, TypeError):
        raise EDAError("Cannot compute consistent finite training aggregates.") from None
    result.summary.update(
        schema_version="sentinelids.eda.v1",
        source="synthetic" if synthetic else "training",
        training_sha256=digest, training_bytes=size,
        software={
            "python": platform.python_version(), "numpy": np.__version__,
            "pandas": pd.__version__, "matplotlib": version("matplotlib"),
        },
        parameters={
            "quantiles": _QUANTILES.copy(), "interpolation": "linear", "std_ddof": 1,
            "near_constant_pct": _DOMINANCE, "rare_below": list(_RARE),
            "absolute_correlation_ge": list(_THRESHOLDS),
            "absolute_skew_upper_bounds": [0.5, 1.0], "tukey_multiplier": _FENCE,
            "histogram_display": "sign(x) * ln(1 + abs(x))", "bins": _BINS,
            "histogram_features": list(_HIST), "png_dpi": _DPI,
        },
    )
    return result


def _counts(ax, names, values, xlabel):
    from matplotlib.ticker import MaxNLocator

    positions = np.arange(len(names))
    bars = ax.barh(positions, values, color="#49616b", height=0.62)
    ax.set_yticks(positions, names)
    ax.invert_yaxis()
    ax.set_xlim(0, max(values) * 1.28)
    ax.bar_label(bars, labels=[f"{v:,}" for v in values], padding=5)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))
    ax.xaxis.set_major_formatter("{x:,.0f}")
    ax.set_xlabel(xlabel)
    ax.grid(axis="x")


def _heatmap(fig, ax, table):
    from matplotlib import colormaps

    matrix = table.set_index("feature").to_numpy()
    palette = colormaps["Greys"].with_extremes(bad="#ffffff")
    mesh = ax.pcolormesh(
        matrix, cmap=palette, vmin=-1, vmax=1, edgecolors="#c0c0c0", linewidth=0.25
    )
    ax.set_aspect("equal")
    ax.invert_yaxis()
    ticks = np.arange(len(matrix)) + 0.5
    ax.set_xticks(ticks, _NUM, rotation=90)
    ax.set_yticks(ticks, _NUM)
    ax.tick_params(length=0, labelsize=10)
    for i, j in np.argwhere(np.isnan(matrix)):
        ax.text(j + 0.5, i + 0.5, "×", ha="center", va="center", fontsize=9)
    bar = fig.colorbar(mesh, ax=ax, shrink=0.78, pad=0.025, ticks=np.linspace(-1, 1, 9))
    bar.set_label("Signed correlation   (× = undefined)")


def _draw(fig, key, result):
    t, s = result.tables, result.summary
    if key == "numerical_histograms":
        axes = fig.subplots(2, 3)
        for ax, name in zip(axes.flat, _HIST, strict=True):
            hist = s["histograms"][name]
            ax.stairs(hist["counts"], hist["edges"], fill=True, color="#49616b")
            ax.set_title(name)
            ax.set_xlim(hist["edges"][0], hist["edges"][-1])
            ax.set_ylim(bottom=0)
            ax.set_ylabel("Records")
            ax.grid(axis="y")
        fig.supxlabel(
            f"Display only   ·   sign(x) × ln(1 + |x|)   ·   {_BINS} bins per panel"
        )
        return
    ax = fig.subplots()
    if key.endswith("_correlation"):
        _heatmap(fig, ax, t[key])
    elif key == "class_distribution":
        _counts(ax, t[key].class_name, t[key]["count"], "Training records")
    elif key == "attack_category_distribution":
        _counts(ax, t[key].attack_cat, t[key]["count"], "Training records")
    elif key == "categorical_cardinality":
        counts = [s["categories"][c]["cardinality"] for c in _CATS]
        _counts(ax, _CATS, counts, "Distinct categories")
    elif key == "iqr_screening":
        _counts(
            ax,
            ["Screened with flags", "Screened without flags", "Zero IQR · excluded"],
            [s["with_flags"], s["screened"] - s["with_flags"], len(s["zero_iqr"])],
            "Numerical predictors",
        )
    else:
        skew = key == "skewness"
        data = t["distribution_shape"].sort_values(
            "abs_skewness" if skew else "zero_pct", ascending=False, kind="stable"
        )
        values = data["skewness" if skew else "zero_pct"].to_numpy()
        positions = np.arange(len(data))
        valid = np.isfinite(values)
        ax.barh(positions[valid], values[valid], height=0.68, color="#49616b")
        ax.set_yticks(positions, data.feature)
        ax.invert_yaxis()
        ax.grid(axis="x")
        if skew:
            ax.set_xscale("symlog", linthresh=1)
            # Explicit linear and decade ticks also work with mathtext disabled.
            low, high = ax.get_xlim()
            ticks = [0] + [
                sign * magnitude
                for sign in (-1, 1)
                for magnitude in (0.5, 1, 10, 100, 1000)
                if low <= sign * magnitude <= high
            ]
            ax.set_xticks(sorted(ticks), [f"{v:g}" for v in sorted(ticks)])
            ax.axvline(0, color="black", lw=0.8)
            for i in positions[~valid]:
                ax.text(
                    0.03, i, "undefined", transform=ax.get_yaxis_transform(),
                    va="center", fontsize=9,
                )
            ax.set_xlabel(
                "Sample skewness   ·   symmetric log display, linear from −1 to 1"
            )
        else:
            ax.set_xlim(0, 100)
            ax.set_xlabel("Training records equal to zero (%)")


_CHARTS = {
    "class_distribution": ("Binary class distribution", (7, 3)),
    "attack_category_distribution": ("Attack categories and normal traffic", (8, 5.8)),
    "categorical_cardinality": ("Categorical feature cardinality", (7, 3.4)),
    "numerical_histograms": ("Selected numerical distributions", (12, 7)),
    "pearson_correlation": ("Pearson correlation", (13, 12)),
    "spearman_correlation": ("Spearman rank correlation", (13, 12)),
    "skewness": ("Numerical feature skewness", (9, 12)),
    "iqr_screening": ("Tukey screening at 1.5 × IQR", (8, 3.5)),
    "zero_distribution": ("Zero frequency by feature", (9, 12)),
}


def _figures(result: EDAResult, directory: Path) -> None:
    """Render one unregistered Agg figure at a time. No GUI or global pyplot state."""
    import matplotlib as mpl
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    style = {
        "font.family": "DejaVu Sans", "font.size": 11, "axes.axisbelow": True,
        "axes.spines.top": False, "axes.spines.right": False,
        "grid.color": "#dadada", "grid.linewidth": 0.65, "text.usetex": False,
        "text.parse_math": False, "svg.hashsalt": "sentinelids-eda-v1",
        "svg.fonttype": "path", "savefig.facecolor": "white",
    }
    prefix = "SYNTHETIC" if result.summary["source"] == "synthetic" else "Training"
    with mpl.rc_context(style):
        for key, (title, size) in _CHARTS.items():
            fig = Figure(figsize=size, layout="constrained")
            FigureCanvasAgg(fig)
            try:
                fig.suptitle(
                    f"{title}\n{prefix} (n = {result.summary['training_rows']:,})",
                    fontsize=13, fontweight="bold", linespacing=1.45,
                )
                _draw(fig, key, result)
                for fmt in ("png", "svg"):
                    with (directory / f"{key}.{fmt}").open("xb") as stream:
                        fig.savefig(
                            stream, format=fmt, dpi=_DPI,
                            metadata={"Date": None} if fmt == "svg" else None,
                        )
            finally:
                fig.clear()
                fig.set_canvas(None)


def _tables(result: EDAResult, directory: Path) -> None:
    for name, table in result.tables.items():
        path = directory / f"{name}.csv"
        with path.open("x", encoding="utf-8", newline="") as stream:
            table.to_csv(stream, index=False, lineterminator="\n", na_rep="")
    path = directory / "eda_summary.json"
    with path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result.summary, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


def _reserve(root: Path, run_id: str | None) -> Path:
    token = uuid4().hex if run_id is None else run_id
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", token):
        raise EDAError("Use 1-48 ASCII letters, digits, hyphens or underscores.")
    base = root / "data" / "work" / "eda"
    if base.is_symlink() or base.is_junction():
        raise EDAError("Linked output directory rejected.")
    base.mkdir(exist_ok=True)
    directory = base / f"run-{token}"
    try:
        directory.mkdir()
    except FileExistsError:
        raise EDAError("Run already exists. Choose a fresh run ID.") from None
    return directory


def run_eda(
    project_root: str | Path = ".", *, run_id: str | None = None,
    approved_manifest_sha256: str | None = None, synthetic: bool = False,
) -> Path:
    """Write a fresh local run. Only a verified SHA256SUMS marks completion."""
    result = analyze_training(
        project_root, approved_manifest_sha256=approved_manifest_sha256,
        synthetic=synthetic,
    )
    try:
        directory = _reserve(Path(project_root), run_id)
        tables, figures = directory / "tables", directory / "figures"
        tables.mkdir()
        figures.mkdir()
        _tables(result, tables)
        _figures(result, figures)
        checks = []
        for folder in (tables, figures):
            for member in sorted(folder.iterdir()):
                if member.is_symlink() or not member.is_file():
                    raise EDAError("Unexpected output member.")
                with member.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").hexdigest()
                checks.append(f"{digest}  {member.relative_to(directory).as_posix()}\n")
        temporary = directory / "SHA256SUMS.tmp"
        with temporary.open("x", encoding="ascii", newline="\n") as out:
            out.writelines(checks)
        temporary.rename(directory / "SHA256SUMS")
    except EDAError:
        raise
    except Exception:
        raise EDAError(
            "Cannot complete local output. Discard any incomplete run."
        ) from None
    return directory


def main(argv: list[str] | None = None) -> int:
    """Standalone research entry point for this block."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", help="New run name under data/work/eda")
    parser.add_argument("--manifest-sha256", help="Independent manifest digest")
    parser.add_argument("--synthetic", action="store_true", help="Mark as synthetic")
    args = parser.parse_args(argv)
    try:
        directory = run_eda(
            run_id=args.run_id, approved_manifest_sha256=args.manifest_sha256,
            synthetic=args.synthetic,
        )
    except EDAError as exc:
        print(f"EDA failed: {exc}", file=sys.stderr)
        return 1
    except Exception:
        print("EDA failed: unexpected analysis error.", file=sys.stderr)
        return 1
    print(directory.as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
