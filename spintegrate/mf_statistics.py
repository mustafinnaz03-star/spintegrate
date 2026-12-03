"""Array-based selection and box plot statistics for saved spectrum integrals."""
from dataclasses import dataclass, replace
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

from .mf_formulas import column_alias, compile_formula
from .table_io import ExcelWriter


def integral_kind(row):
    return 'direct' if row['analysis_method'] == 'direct' else 'lorentzian'


@dataclass(frozen=True)
class IntegralSeries:
    number: np.ndarray
    value: np.ndarray


def build_series(rows, kind, columns, *, source_columns=None, formulas=()):
    """Evaluate columns per archive before filtering and sorting by spectrum number."""
    columns = tuple(dict.fromkeys(columns))
    sources = tuple(source_columns) if source_columns is not None else columns
    aliases = {name: column_alias(i) for i, name in enumerate(sources)}
    programs = []
    for formula in formulas:
        if formula.name in aliases:
            raise ValueError('Имя метрики уже используется.')
        references, evaluate = compile_formula(formula.expression, aliases.values())
        alias = column_alias(len(aliases))
        aliases[formula.name] = alias
        programs.append((alias, references, evaluate))
    required = {aliases[name] for name in columns}
    for alias, references, _ in reversed(programs):
        if alias in required:
            required.update(references)

    inputs = [(aliases[name], name) for name in sources if aliases[name] in required]
    data = {alias: [] for alias, _ in inputs}
    numbers = []
    nonnumeric = 0
    for row in rows:
        if not row['readable'] or integral_kind(row) != kind:
            continue
        integrals = row['integrals']
        try:
            number = float(row['spectrum_number'])
        except (ValueError, TypeError):
            number = np.nan
        if not np.isfinite(number):
            nonnumeric += bool(integrals)
            continue
        numbers.append(number)
        for alias, name in inputs:
            data[alias].append(integrals.get(name, np.nan))

    evaluated = {alias: np.asarray(values, dtype=float) for alias, values in data.items()}
    for alias, _, evaluate in programs:
        if alias in required:
            evaluated[alias] = evaluate(evaluated)
    order = np.argsort(numbers, kind='stable')
    x = np.asarray(numbers, dtype=float)[order]
    series = {}
    for name in columns:
        y = evaluated[aliases[name]][order]
        valid = np.isfinite(y)
        series[name] = IntegralSeries(x[valid], y[valid])
    return series, nonnumeric


@dataclass(frozen=True)
class MFRegion:
    number: int
    value: float
    bounds: tuple[float, float, float, float]
    mode: str
    columns: tuple[str, ...]

    def __post_init__(self):
        xlow, xhigh, ylow, yhigh = self.bounds
        if not np.isfinite((self.value, *self.bounds)).all() or xlow >= xhigh or ylow >= yhigh:
            raise ValueError('Задайте конечное число и прямоугольник ненулевого размера.')
        size = len(set(self.columns))
        if (size != len(self.columns) or size == 0 or self.mode not in ('all', 'single', 'group', 'by_column')
                or self.mode == 'single' and size != 1 or self.mode == 'group' and size < 2):
            raise ValueError('Выберите столбцы для указанного режима отбора.')


def region_samples(series, region):
    """Return one pooled sample, including points on the rectangle edges."""
    xlow, xhigh, ylow, yhigh = region.bounds
    samples = []
    for name in region.columns:
        points = series[name]
        start, stop = points.number.searchsorted(xlow), points.number.searchsorted(xhigh, side='right')
        values = points.value[start:stop]
        samples.append(values[(values >= ylow) & (values <= yhigh)])
    return np.concatenate(samples)


def summarize(sample):
    """Tukey box, 1.5 IQR fences, and whiskers at the last observed inliers."""
    count = len(sample)
    if not count:
        return {'count': 0}
    q1, median, q3 = map(float, np.percentile(sample, [25, 50, 75], method='linear'))
    iqr = q3 - q1
    low, high = q1 - 1.5*iqr, q3 + 1.5*iqr
    mask = (sample >= low) & (sample <= high)
    inliers = sample[mask]
    # With a zero-width central box the median is observed. For a small sample,
    # interpolated quartiles may sit beyond the most extreme inlier.
    whisker_low = min(float(inliers.min()), q1) if len(inliers) else q1
    whisker_high = max(float(inliers.max()), q3) if len(inliers) else q3
    std = float(np.std(sample, ddof=1)) if count > 1 else None
    fliers = sample[~mask]
    return dict(count=count, mean=float(np.mean(sample)), median=median, q1=q1, q3=q3, iqr=iqr,
                std_sample=std, sem=std/np.sqrt(count) if std is not None else None,
                minimum=float(sample.min()), maximum=float(sample.max()), lower_fence=low, upper_fence=high,
                whisker_low=whisker_low, whisker_high=whisker_high,
                outlier_count=len(fliers), outlier_values=fliers.tolist())


def summarize_regions(series, regions):
    """Calculate one statistics record per box in rectangle and column order."""
    reports = []
    for region in regions:
        separate = region.mode == 'by_column'
        boxes = (replace(region, columns=(name,)) for name in region.columns) if separate else (region,)
        for box in boxes:
            stats = summarize(region_samples(series, box))
            if stats['count'] or not separate:
                reports.append((box, stats))
    return reports


STAT_COLUMNS = ('count', 'mean', 'median', 'q1', 'q3', 'iqr', 'std_sample', 'sem', 'minimum', 'maximum',
                'lower_fence', 'upper_fence', 'whisker_low', 'whisker_high', 'outlier_count', 'outlier_values')


def write_statistics(path, folder, kind, reports):
    """Write the exact stats used in the figure, atomically, in the app's Excel format."""
    path = Path(path)
    temp = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-16', newline='', dir=path.parent,
                                prefix='.spintegrate-mf-', suffix='.tmp', delete=False) as stream:
            temp = Path(stream.name)
            writer = ExcelWriter(stream)
            writer.writerow(['source_folder', 'integral_method', 'region_number', 'region_value', 'point_filter',
                             'integral_columns', 'spectrum_number_min', 'spectrum_number_max',
                             'integral_min_bound', 'integral_max_bound', *STAT_COLUMNS])
            for region, stats in reports:
                values = [stats.get(name) for name in STAT_COLUMNS[:-1]]
                writer.writerow([str(folder), kind, region.number, region.value, region.mode,
                                 json.dumps(region.columns, ensure_ascii=False), *region.bounds,
                                 *values, json.dumps(stats.get('outlier_values', []), allow_nan=False)])
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
