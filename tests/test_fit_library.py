"""Folder review of legacy and current portable fits, without the inputs or CSV."""
import json
import shutil
from pathlib import Path

import numpy as np
import pytest

from spintegrate.core import Spectrum, analyze, batch_analyze, load_analysis, save_analysis
from spintegrate.demo import demo_raw
from spintegrate.fit_library import fit_filename, scan_fit_folder
from test_pdata_direct import direct_recipe


def test_fit_folder_reads_mixed_archives_in_experiment_order(tmp_path, monkeypatch):
    legacy = Path(__file__).resolve().parents[1]/'examples'/'demo_integrals.fits'/'000001.spfit'
    library = tmp_path/'library'
    library.mkdir()
    # The archive's source, not its obsolescent sequence filename, identifies experiment 1.
    shutil.copyfile(legacy, library/'009972.spfit')
    recipe = direct_recipe()
    recipe.processing.source_mode = 'pdata'
    recipe.integrals[0].name = 'Direct only'
    x = np.linspace(2., 5., 100)
    y = np.full_like(x, 10.)
    missing_source = tmp_path/'originals'/'10'/'pdata'/'2'
    spectrum = Spectrum(x, y, y.astype(complex), 400., 1200., str(missing_source), (0., 0.), [],
                        'pdata', {'acquisition': {'RG': 7.35, 'NS': 8}})
    analysis = analyze(spectrum, recipe)
    save_analysis(library/'000001.SPFIT', analysis, recipe)
    (library/'bad.spfit').write_bytes(b'broken .spfit content')
    (library/'readme.txt').write_text('Not an archive', encoding='utf-8')
    assert not missing_source.exists()

    # Importing the list should not decompress all spectra and fit components.
    with np.load(legacy, allow_pickle=False) as archive:
        archive_type = type(archive)
    getitem = archive_type.__getitem__

    def metadata_only(self, key):
        assert key == 'metadata', f'Unexpected array loaded during scanning: {key}'
        return getitem(self, key)

    monkeypatch.setattr(archive_type, '__getitem__', metadata_only)
    rows = scan_fit_folder(library)
    assert len(rows) == 3
    legacy_row, current_row = [row for row in rows if row['readable']]
    assert legacy_row['filename'] == '009972.spfit'
    assert legacy_row['spectrum_number'] == '1'
    assert legacy_row['source_mode'] == 'raw' and legacy_row['analysis_method'] == 'lorentzian'
    assert legacy_row['integrals']['signal'] > 0
    assert current_row['filename'] == '000001.SPFIT'
    assert current_row['spectrum_number'] == '10'
    assert current_row['source_mode'] == 'pdata' and current_row['analysis_method'] == 'direct'
    assert current_row['status'] == analysis.status
    assert current_row['integrals'] == analysis.integrals
    assert current_row['RG'] == pytest.approx(7.35) and current_row['NS'] == 8
    assert Path(current_row['fit_file']) == library/'000001.SPFIT'
    corrupt, = [row for row in rows if not row['readable']]
    assert corrupt['filename'] == 'bad.spfit'
    assert corrupt['status'] == 'error' and corrupt['warnings']


def test_fit_folder_recursion_and_cancellation(tmp_path):
    legacy = Path(__file__).resolve().parents[1]/'examples'/'demo_integrals.fits'/'000001.spfit'
    (tmp_path/'nested').mkdir()
    shutil.copyfile(legacy, tmp_path/'nested'/'saved.spfit')
    assert scan_fit_folder(tmp_path) == []
    rows = scan_fit_folder(tmp_path, recursive=True)
    assert [Path(row['filename']) for row in rows] == [Path('nested/saved.spfit')]
    assert scan_fit_folder(tmp_path, recursive=True, cancelled=lambda: True) == []


def test_refresh_reuses_only_unchanged_readable_archive_metadata(tmp_path, monkeypatch):
    from spintegrate import fit_library

    example = Path(__file__).resolve().parents[1]/'examples'/'demo_integrals.fits'/'000001.spfit'
    fixed = tmp_path/'fixed.spfit'
    changing = tmp_path/'changing.spfit'
    shutil.copyfile(example, fixed)
    changing.write_bytes(b'incomplete write')
    cache = {}
    reads = []
    original = fit_library._read_row

    def track(path):
        reads.append(path.name)
        return original(path)

    monkeypatch.setattr(fit_library, '_read_row', track)
    assert len(scan_fit_folder(tmp_path, cache=cache)) == 2 and len(cache) == 1
    reads.clear()
    shutil.copyfile(example, changing)
    assert all(row['readable'] for row in scan_fit_folder(tmp_path, cache=cache))
    assert reads == ['changing.spfit']
    reads.clear()
    changing.write_bytes(b'incomplete again')
    rows = scan_fit_folder(tmp_path, cache=cache)
    assert [row['filename'] for row in rows if not row['readable']] == ['changing.spfit']
    assert reads == ['changing.spfit']


def test_batch_archives_keep_duplicate_experiments_distinct_and_portable(tmp_path):
    inputs = tmp_path/'source'
    sources = [('first', '42', 1.), ('second', '42', .4), ('third', '42__2', .7)]
    for group, number, multiplier in sources:
        raw = demo_raw(multiplier)
        target = inputs/group/f'{number}.npz'
        target.parent.mkdir(parents=True)
        np.savez(target, fid=raw.fid, sf_mhz=raw.sf_mhz, sw_hz=raw.sw_hz, carrier_ppm=raw.carrier_ppm)
    recipe = direct_recipe(5.0, 5.55)
    out = tmp_path/'out.csv'
    rows, stopped = batch_analyze(inputs, recipe, out)
    assert not stopped
    assert [row['spectrum_number'] for row in rows] == ['42', '42', '42__2']
    assert [Path(row['fit_file']).name for row in rows] == [
        'spectrum_42.spfit', 'spectrum_42__3.spfit', 'spectrum_42__2.spfit']
    assert rows[1]['integral__area'] != pytest.approx(rows[0]['integral__area'])
    # Copied/renamed archives retain the original experiment and source ID.
    moved = tmp_path/'old archive collection'
    moved.mkdir()
    for i, row in enumerate(rows):
        copied = moved/f'archive_{i}.spfit'
        shutil.copyfile(row['fit_file'], copied)
        assert load_analysis(copied)[0].integrals['area'] == row['integral__area']
    inputs.rename(tmp_path/'moved originals')
    restored = scan_fit_folder(moved)
    assert len(restored) == 3
    assert {row['spectrum_id']: row['integrals']['area'] for row in restored} == {
        row['spectrum_id']: row['integral__area'] for row in rows}
    assert all(row['readable'] for row in restored)
    assert [row['spectrum_number'] for row in restored] == ['42', '42', '42__2']


def test_saved_experimental_fit_is_viewable_and_preserves_missing_integral(tmp_path):
    legacy = Path(__file__).resolve().parents[1]/'examples'/'demo_integrals.fits'/'000001.spfit'
    with np.load(legacy, allow_pickle=False) as template:
        arrays = dict(template.items())
    metadata = json.loads(str(arrays['metadata'].item()))
    metadata['session']['fit'].update(keep_peak_signs=True, reject_cancelled_integrals=True)
    metadata['status'] = 'warning'
    metadata['integrals']['signal'] = None
    arrays['metadata'] = np.array(json.dumps(metadata))
    target = tmp_path/'experimental.spfit'
    with target.open('wb') as stream:
        np.savez_compressed(stream, **arrays)

    row, = scan_fit_folder(tmp_path)
    assert row['readable'] and row['status'] == 'warning'
    assert np.isnan(row['integrals']['signal'])
    restored, _ = load_analysis(target)
    np.testing.assert_array_equal(restored.spectrum.intensity, arrays['spectrum_intensity'])
    assert np.isnan(restored.integrals['signal'])


def test_fit_filename_accepts_unicode_and_sanitizes_windows_path_characters():
    assert fit_filename('0345') == 'spectrum_0345.spfit'
    assert fit_filename('Опыт 21') == 'spectrum_Опыт 21.spfit'
    filename = fit_filename('../sample:*?\"<>|/45')
    assert filename.startswith('spectrum_') and filename.endswith('.spfit')
    assert '45' in filename
    assert not set(filename) & set(':/\\*?"<>|')
