"""Optional per-experiment acquisition parameters; never normalize intensities."""
from pathlib import Path

import nmrglue as ng
import numpy as np


def acquisition_values(parameters):
    result = {'RG': None, 'NS': None}
    for key in result:
        try:
            raw = np.asarray(parameters[key])
            if raw.size != 1 or raw.dtype.kind == 'b':
                continue
            value = float(raw.item())
            if not np.isfinite(value) or value < 0:
                continue
            if key == 'NS':
                if value < 1 or not value.is_integer():
                    continue
                value = int(value)
            result[key] = value
        except (KeyError, TypeError, ValueError, OverflowError):
            pass
    return result


def read_acquisition(path, source_type='raw'):
    """pdata reads its parent experiment's acqus, never procs or another spectrum."""
    path = Path(path)
    try:
        if path.suffix.lower() == '.npz':
            with np.load(path, allow_pickle=False) as data:
                return acquisition_values(data)
        if source_type == 'pdata':
            if path.name == '1r':
                path = path.parent
            if path.parent.name.lower() == 'pdata':
                path = path.parent.parent
        acq = path / 'acqus'
        if acq.is_file():
            return acquisition_values(ng.bruker.read_jcamp(str(acq)))
    except (OSError, ValueError, TypeError, IndexError, EOFError):
        pass
    return acquisition_values({})


def spectrum_acquisition(spectrum):
    metadata = spectrum.processing_metadata
    if 'acquisition' in metadata:
        return acquisition_values(metadata['acquisition'])
    # Older portable fit files may predate stored RG/NS; use the source if available.
    return read_acquisition(spectrum.source, spectrum.source_type)
