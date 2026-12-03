"""Portable identities, filenames, and metadata-only .spfit folder browsing."""
import json
import re
from pathlib import Path, PurePath, PureWindowsPath
from stat import S_ISREG
from zipfile import BadZipFile
from zlib import error as DecompressionError

import numpy as np

from .acquisition import acquisition_values


def spectrum_number(source, source_mode='raw'):
    """Derive the experiment label using saved paths, even on another OS."""
    source = str(source)
    windows = PureWindowsPath(source)
    path = windows if windows.drive or '\\' in source else PurePath(source)
    if source_mode == 'pdata':
        if path.name.lower() in ('1r', '1i'):
            path = path.parent
        if path.parent.name.lower() == 'pdata':
            path = path.parent.parent
    elif path.name.lower() in ('fid', 'ser'):
        path = path.parent
    elif path.suffix.lower() == '.npz':
        return path.stem
    return path.name


def fit_filename(number):
    """Put the actual experiment label in a filename usable on Windows."""
    label = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', str(number)).strip(' .')
    # Leave room for the suffix and avoid running afoul of the filename limit
    # for labels with non-ASCII characters.
    label = label.encode('utf-8')[:160].decode('utf-8', errors='ignore').rstrip(' .')
    return f'spectrum_{label}.spfit' if label else 'spectrum.spfit'


def batch_fit_filenames(numbers):
    """Give duplicate labels deterministic suffixes without shadowing other labels."""
    names = [fit_filename(number) for number in numbers]
    reserved = {name.casefold() for name in names}
    used = set()
    counters = {}
    result = []
    for original in names:
        key = original.casefold()
        name = original
        if key in used:
            stem = Path(original).stem
            suffix = counters.get(key, 2)
            name = f'{stem}__{suffix}.spfit'
            while name.casefold() in reserved or name.casefold() in used:
                suffix += 1
                name = f'{stem}__{suffix}.spfit'
            counters[key] = suffix+1
        used.add(name.casefold())
        result.append(name)
    return result


def read_fit_metadata(archive):
    """Read the small JSON entry, without decompressing the fitted arrays."""
    metadata = json.loads(str(archive['metadata'].item()))
    if (not isinstance(metadata, dict) or metadata.get('format') != 'spintegrate-fit'
            or metadata.get('version') != 1):
        raise ValueError('Неподдерживаемый формат файла подгонки.')
    return metadata


def _read_row(path):
    with np.load(path, allow_pickle=False) as archive:
        metadata = read_fit_metadata(archive)
    spectrum = metadata['spectrum']
    source = spectrum['source']
    recipe = metadata['session']
    source_mode = spectrum.get('source_type', recipe.get('processing', {}).get('source_mode', 'raw'))
    method = metadata.get('method', recipe.get('analysis_method', 'lorentzian'))
    notes = metadata['notes']
    if (not all(isinstance(value, str) for value in (source, source_mode, method, metadata['status']))
            or not isinstance(metadata['integrals'], dict)
            or not isinstance(notes, list) or not isinstance(metadata.get('regions'), list)
            or not isinstance(metadata['errors'], dict)):
        raise ValueError('Повреждены сведения о подгонке.')
    return dict(spectrum_number=str(metadata.get('spectrum_number') or spectrum_number(source, source_mode)),
                spectrum_id=str(metadata.get('spectrum_id') or source or path.stem),
                source_path=source, source_mode=source_mode, analysis_method=method,
                status=metadata['status'], warnings=' | '.join(notes), readable=True,
                integrals={name: float('nan') if value is None else float(value)
                           for name, value in metadata['integrals'].items()},
                **acquisition_values(spectrum.get('processing_metadata', {}).get('acquisition', {})))


def _natural_key(value):
    key = []
    for text in re.split(r'([0-9]+)', value):
        if text.isascii() and text.isdecimal():
            significant = text.lstrip('0')
            key.append((0, len(significant), significant))
        else:
            key.append((1, text.casefold()))
    return key


def scan_fit_folder(folder, recursive=False, cancelled=None, *, cache=None):
    """List archive summaries. A bad file is visible without blocking other rows."""
    root = Path(folder).resolve()
    if not root.is_dir():
        raise ValueError('Выберите существующую папку файлов подгонки.')
    rows = []
    refreshed = {}
    paths = root.rglob('*') if recursive else root.iterdir()
    for path in paths:
        if cancelled and cancelled():
            return rows
        if path.suffix.lower() != '.spfit':
            continue
        try:
            info = path.stat()
        except (FileNotFoundError, NotADirectoryError):
            continue
        if not S_ISREG(info.st_mode):
            continue
        filename = path.relative_to(root).as_posix()
        signature = (info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino)
        previous = cache.get(path) if cache is not None else None
        if previous is not None and previous[0] == signature:
            row = previous[1]
        else:
            try:
                row = _read_row(path)
            except (ValueError, KeyError, TypeError, AttributeError, OSError,
                    EOFError, OverflowError, BadZipFile, DecompressionError) as exc:
                row = dict(spectrum_number='', spectrum_id=filename, source_path='', source_mode='',
                           analysis_method='', status='error', warnings=str(exc), readable=False,
                           integrals={}, RG=None, NS=None)
        if cache is not None and row['readable']:
            refreshed[path] = (signature, row)
        rows.append(dict(row, filename=filename, fit_file=str(path)))
    if cache is not None:
        cache.clear()
        cache.update(refreshed)
    return sorted(rows, key=lambda row: (_natural_key(row['spectrum_number'] or row['filename']),
                                         _natural_key(row['filename']), row['filename']))
