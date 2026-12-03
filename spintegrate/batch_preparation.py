"""Shared preprocessing for batch screening, previews and quantitative analysis."""
from pathlib import Path


class BatchPreparation:
    def __init__(self, root, paths, session, align=None):
        from .core import load_source, process_for_batch, align_spectrum, align_regions
        self.root, self.paths, self.session = Path(root), list(paths), session
        self.alignment_enabled = session.alignment.enabled if align is None else bool(align)
        self.reference = self.first = None
        self.reference_id = ''
        if self.alignment_enabled and self.paths:
            self.reference_id = self.paths[0].relative_to(self.root).as_posix()
            try:
                self.reference = process_for_batch(load_source(self.paths[0], session.processing), session)
                if session.alignment.mode == 'global':
                    aligned, info = align_spectrum(self.reference, self.reference, session.alignment,
                                                   self.reference_id, first=True)
                    self.first = (aligned, None, {}, info)
                else:
                    self.first = align_regions(self.reference, self.reference, session, self.reference_id, first=True)
                    if len(self.first[2]) == len(session.regions):
                        raise ValueError('No processing region in the first spectrum can be aligned.')
            except Exception as exc:
                raise ValueError(f'Cannot align to the first spectrum ({self.reference_id}): {exc}') from exc

    def prepare(self, path, number):
        from .core import load_source, process_for_batch, align_spectrum, align_regions
        session = self.session
        if self.first is not None and number == 1:
            return self.first
        spectrum = process_for_batch(load_source(path, session.processing), session)
        if not self.alignment_enabled:
            return spectrum, None, {}, None
        if session.alignment.mode == 'global':
            spectrum, info = align_spectrum(self.reference, spectrum, session.alignment, self.reference_id)
            return spectrum, None, {}, info
        return align_regions(self.reference, spectrum, session, self.reference_id)
