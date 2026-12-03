"""Reusable scalar screening rules; no region integrals or Lorentzian fits."""
import copy
from dataclasses import dataclass
from pathlib import Path

import nmrglue as ng
import numpy as np


@dataclass
class ScreeningSettings:
    enabled: bool = False
    metric: str = 'rg'  # rg / abs_integral / signal
    low: float | None = None
    high: float | None = None
    signal_ppm: float | None = None
    integral_low_ppm: float | None = None
    integral_high_ppm: float | None = None
    integral_abs: bool = True

    def validate(self, require_signal=False):
        if (type(self.enabled) is not bool or type(self.integral_abs) is not bool
                or self.metric not in ('rg', 'abs_integral', 'signal')):
            raise ValueError('Некорректные настройки отбора спектров.')
        for value in (self.low, self.high, self.signal_ppm, self.integral_low_ppm, self.integral_high_ppm):
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not np.isfinite(value)):
                raise ValueError('Параметры отбора должны быть конечными числами.')
        if self.low is not None and self.high is not None and self.low > self.high:
            raise ValueError('Нижняя граница отбора больше верхней.')
        if self.metric == 'signal' and (self.enabled or require_signal) and self.signal_ppm is None:
            raise ValueError('Выберите сигнал на графике или задайте его ppm.')
        if self.metric == 'abs_integral':
            if (self.integral_low_ppm is None) != (self.integral_high_ppm is None):
                raise ValueError('Задайте обе границы ppm или выберите весь спектр.')
            if self.integral_low_ppm is not None and self.integral_low_ppm >= self.integral_high_ppm:
                raise ValueError('Нижняя граница ppm должна быть меньше верхней.')

    def accepts(self, value):
        return (np.isfinite(value) and (self.low is None or value >= self.low)
                and (self.high is None or value <= self.high))


def spectrum_identity(root, path, number, source_mode):
    path = Path(path)
    experiment = path.parent.parent if source_mode == 'pdata' and path.parent.name.lower() == 'pdata' else path
    return dict(sequence_index=number, spectrum_number=experiment.stem if experiment.is_file() else experiment.name,
                spectrum_id=path.relative_to(root).as_posix(), source_path=str(path.resolve()))


def receiver_gain(path, processing):
    from .core import resolve_pdata_path
    path = Path(path)
    if processing.source_mode == 'pdata':
        path = resolve_pdata_path(path, processing.pdata_procno).parent.parent
    elif path.suffix.lower() == '.npz':
        with np.load(path, allow_pickle=False) as data:
            if 'RG' not in data or np.asarray(data['RG']).size != 1:
                raise ValueError('RG отсутствует в файле NPZ.')
            value = float(np.asarray(data['RG']).item())
        if not np.isfinite(value) or value < 0:
            raise ValueError('Некорректное значение RG.')
        return value
    acq = path / 'acqus'
    if not acq.is_file():
        raise ValueError('Не найден acqus с параметром RG.')
    value = float(ng.bruker.read_jcamp(str(acq)).get('RG', np.nan))
    if not np.isfinite(value) or value < 0:
        raise ValueError('RG отсутствует или имеет некорректное значение.')
    return value


def signal_trace(spectrum, session, ppm, region_views=None, region_errors=None):
    """Use the narrowest saved baseline context containing the selected ppm."""
    regions = [r for r in session.regions if r.low <= ppm <= r.high]
    if not regions:
        return spectrum.ppm, spectrum.intensity, ''
    region = min(regions, key=lambda r: (r.high-r.low, r.name))
    if region.name in (region_errors or {}):
        raise ValueError((region_errors or {})[region.name])
    source = (region_views or {}).get(region.name, spectrum)
    x, corrected, _ = _context_trace(source, session, region, include_abs=False)
    return x, corrected, region.name


def _has_magnitude(spectrum):
    metadata = spectrum.processing_metadata
    return spectrum.source_type != 'pdata' or metadata.get('has_imaginary', metadata.get('has_imag', False))


def _context_trace(source, session, region, include_abs):
    """Correct the phased intensity locally, retaining the genuine imaginary channel."""
    from .core import baseline_correct, integration_segment
    has_abs = include_abs and _has_magnitude(source)
    if region is None or region.baseline.method == 'none':
        magnitude = np.abs(source.complex_spectrum) if has_abs else None
        return source.ppm, source.intensity, magnitude
    x, y = integration_segment(source.ppm, source.intensity, region.low, region.high)
    if session.analysis_method == 'direct':
        corrected, _, _ = baseline_correct(x, y, region.baseline)
    else:
        # Match the Lorentz fitter's native bins when estimating the baseline.
        mask = (source.ppm >= region.low) & (source.ppm <= region.high)
        native = source.ppm[mask]
        _, baseline, _ = baseline_correct(native, source.intensity[mask], region.baseline)
        corrected = y - np.interp(x, native, baseline)
    magnitude = None
    if has_abs:
        if session.processing.phase == 'abs':
            magnitude = np.abs(corrected)
        else:
            imag = np.interp(x, source.ppm, source.complex_spectrum.imag)
            magnitude = np.hypot(corrected, imag)
    return x, corrected, magnitude


def screening_traces(spectrum, session, low, high, *, include_abs=False,
                     region_views=None, region_errors=None, preview=False):
    """Prepare contiguous pieces in recipe regions and the gaps between them.

    Integrating the pieces separately avoids inventing an interpolated ramp
    where the local correction or regional alignment changes at a boundary.
    """
    from .core import integration_segment
    if not np.isfinite([low, high]).all() or low >= high:
        raise ValueError('Нужны две различные конечные границы окна отбора.')
    contexts = sorted((r for r in session.regions if r.low < high and low < r.high),
                      key=lambda r: (r.high-r.low, r.name))
    cuts = {low, high}
    for region in contexts:
        cuts.update(v for v in (region.low, region.high) if low < v < high)
    cuts = sorted(cuts)
    views, errors = region_views or {}, region_errors or {}
    traces, warnings, cache = [], [], {}
    for start, stop in zip(cuts, cuts[1:]):
        region = next((r for r in contexts if r.low <= start and stop <= r.high), None)
        key = region.name if region is not None else None
        if key not in cache:
            try:
                if key in errors:
                    raise ValueError(errors[key])
                cache[key] = _context_trace(views.get(key, spectrum), session, region, include_abs)
            except (ValueError, np.linalg.LinAlgError) as exc:
                if not preview:
                    raise
                warnings.append(f'{key}: {exc}')
                if None not in cache:
                    cache[None] = _context_trace(spectrum, session, None, include_abs)
                cache[key] = cache[None]
        x, intensity, magnitude = cache[key]
        points, corrected = integration_segment(x, intensity, start, stop)
        absolute = np.interp(points, x, magnitude) if magnitude is not None else None
        traces.append((points, corrected, absolute))
    return traces, warnings


def screening_value(path, spectrum, session, region_views=None, region_errors=None):
    rule = session.screening
    rule.validate(require_signal=True)
    if rule.metric == 'rg':
        return receiver_gain(path, session.processing)
    if rule.metric == 'abs_integral':
        if rule.integral_abs and not _has_magnitude(spectrum):
            raise ValueError('Для метрики abs в pdata нужен мнимый канал 1i.')
        low = spectrum.ppm[0] if rule.integral_low_ppm is None else rule.integral_low_ppm
        high = spectrum.ppm[-1] if rule.integral_high_ppm is None else rule.integral_high_ppm
        traces, _ = screening_traces(spectrum, session, low, high, include_abs=rule.integral_abs,
                                     region_views=region_views, region_errors=region_errors)
        return sum(float(np.trapezoid(magnitude if rule.integral_abs else intensity, x))
                   for x, intensity, magnitude in traces)
    x, y, _ = signal_trace(spectrum, session, rule.signal_ppm, region_views, region_errors)
    if not x[0] <= rule.signal_ppm <= x[-1]:
        raise ValueError('Выбранная частота выходит за ppm-диапазон спектра.')
    return float(np.interp(rule.signal_ppm, x, y))


def screening_recipe(session):
    from .phase_transfer import batch_processing_settings
    result = copy.deepcopy(session)
    result.validate()
    result.screening.validate(require_signal=True)
    batch_processing_settings(result)
    return result


def screening_uses_alignment(session):
    """Only an integral metric may align spectra; RG and point intensity never do."""
    return session.screening.metric == 'abs_integral' and session.alignment.enabled


def scan_spectra(root, session, recursive=True, progress=None, cancelled=None):
    from .core import discover_spectra
    from .batch_preparation import BatchPreparation
    session = screening_recipe(session)
    root = Path(root)
    paths = discover_spectra(root, recursive, session.processing.source_mode, session.processing.pdata_procno)
    if not paths:
        raise ValueError('Спектры не найдены.')
    preparation = BatchPreparation(root, paths, session, align=screening_uses_alignment(session))
    rows, stopped = [], False
    for number, path in enumerate(paths, 1):
        if cancelled and cancelled():
            stopped = True
            break
        row = spectrum_identity(root, path, number, session.processing.source_mode)
        row.update(value=None, passed=False, error='')
        try:
            spectrum, views, errors, _ = preparation.prepare(path, number)
            value = screening_value(path, spectrum, session, views, errors)
            if not np.isfinite(value):
                raise ValueError('Метрика вернула нечисловое значение.')
            row.update(value=float(value), passed=bool(session.screening.accepts(value)))
        except Exception as exc:
            row['error'] = str(exc)
        rows.append(row)
        if progress:
            progress(number, len(paths), row)
    return rows, stopped
