"""File-format, acquisition provenance and portable RG/NS regression checks."""
import csv
import io
import shutil

import nmrglue as ng
import numpy as np
import pytest

from spintegrate.acquisition import acquisition_values, spectrum_acquisition
from spintegrate.core import (BaselineSettings, FitRegion, IntegrationRegion, Session,
                             analyze, batch_analyze, load_analysis, load_batch_results,
                             load_raw, process, save_analysis, write_batch_csv)
from spintegrate.demo import demo_raw, demo_session
from spintegrate.table_io import ExcelWriter, open_table, table_number, table_reader
from test_pdata_direct import write_pdata_fixture


@pytest.mark.parametrize('decimal', ['.', ','])
def test_excel_format_round_trip_without_precision_loss(tmp_path, monkeypatch, decimal):
    import spintegrate.table_io as tables
    monkeypatch.setattr(tables, 'decimal_separator', lambda: decimal)
    session = demo_session()
    session.integrals[0].name = 'Площадь, "сигнал"\t1\nстрока'
    out = tmp_path/'areas.csv'
    session.save(out.with_suffix('.settings.json'))
    row = dict(spectrum_number='12', spectrum_id='12/pdata/1', RG=71.25, NS=128,
               integral__signal=-1.2345678901234567e-9)
    row['integral__'+session.integrals[0].name] = 9876.54321098765
    write_batch_csv(out, [row], session)
    assert out.read_bytes().startswith(b'\xff\xfe')
    # Independent parser, rather than testing only our own reader against writer.
    with out.open(encoding='utf-16', newline='') as stream:
        records = list(csv.reader(stream, delimiter='\t'))
    assert len(records) == 2 and len(records[0]) == len(records[1]) == 6
    assert records[0][4] == session.integrals[0].name
    assert records[1][2] == '71'+decimal+'25'
    assert records[1][3] == '128'
    restored, _ = load_batch_results(out)
    assert restored[0]['RG'] == 71.25 and restored[0]['NS'] == 128
    for area in session.integrals:
        key = 'integral__'+area.name
        assert restored[0][key] == row[key]


@pytest.mark.parametrize('delimiter', [',', ';', '\t'])
@pytest.mark.parametrize('directive', [True, False])
def test_reader_accepts_historical_and_excel_tables(delimiter, directive):
    stream = io.StringIO()
    if directive:
        stream.write('sep='+delimiter+'\n')
    writer = csv.writer(stream, delimiter=delimiter)
    writer.writerow(['spectrum_number', 'spectrum_id', 'Область, 1'])
    writer.writerow(['1', '1/pdata/1', '-123,45' if delimiter != ',' else '-123.45'])
    stream.seek(0)
    rows = list(table_reader(stream))
    assert table_number(rows[0]['Область, 1']) == -123.45


@pytest.mark.parametrize('values, expected', [
    ({}, {'RG': None, 'NS': None}),
    ({'RG': 0, 'NS': 1}, {'RG': 0., 'NS': 1}),
    ({'RG': 64.5, 'NS': 32.}, {'RG': 64.5, 'NS': 32}),
    ({'RG': float('nan'), 'NS': 0}, {'RG': None, 'NS': None}),
    ({'RG': -1, 'NS': 1.5}, {'RG': None, 'NS': None}),
    ({'RG': [1, 2], 'NS': True}, {'RG': None, 'NS': None}),
])
def test_optional_acquisition_validation(values, expected):
    assert acquisition_values(values) == expected


@pytest.mark.parametrize('mode', ['raw', 'pdata'])
def test_per_spectrum_rg_ns_survive_processing_batch_and_portable_fit(tmp_path, mode):
    root = tmp_path/'inputs'
    root.mkdir()
    recipe = demo_session()
    recipe.processing.source_mode = mode
    recipe.processing.lb_hz = 0.
    recipe.processing.phase = 'none'
    recipe.processing.zero_fill_factor = 1
    recipe.analysis_method = 'direct'
    recipe.regions = [FitRegion('fit', 3., 7., BaselineSettings(method='none'))]
    recipe.integrals = [IntegrationRegion('area', 'fit', 4., 6.)]
    for number, (rg, ns) in enumerate([(16., 2), (71.25, 128)], 1):
        if mode == 'pdata':
            directory = root/str(number)/'pdata'/'2'
            write_pdata_fixture(directory, values=np.full(128, 32.), nc_proc=0)
            ng.bruker.write_jcamp({'_coreheader': ['##TITLE= Acquisition export test'],
                                  '_comments': [], 'RG': rg, 'NS': ns},
                                 str(directory.parent.parent/'acqus'))
            recipe.processing.pdata_procno = '2'
        else:
            raw = demo_raw()
            np.savez(root/f'{number}.npz', fid=raw.fid, sf_mhz=raw.sf_mhz,
                     sw_hz=raw.sw_hz, carrier_ppm=raw.carrier_ppm, RG=rg, NS=ns)
    out = tmp_path/'integrals.csv'
    rows, stopped = batch_analyze(root, recipe, out)
    assert not stopped
    assert [(r['RG'], r['NS']) for r in rows] == [(16., 2), (71.25, 128)]
    # Same spectral data, different acquisition metadata: no implicit normalization.
    assert rows[0]['integral__area'] == rows[1]['integral__area']
    shutil.rmtree(root)
    restored, _ = load_batch_results(out)
    for row, expected in zip(restored, [(16., 2), (71.25, 128)]):
        assert (row['RG'], row['NS']) == expected
        fit, _ = load_analysis(row['fit_file'])
        assert spectrum_acquisition(fit.spectrum) == dict(zip(('RG', 'NS'), expected))


def test_missing_metadata_is_empty_not_zero(tmp_path):
    recipe = demo_session()
    analysis = analyze(process(demo_raw(), recipe.processing), recipe)
    save_analysis(tmp_path/'fit.spfit', analysis, recipe)
    restored, _ = load_analysis(tmp_path/'fit.spfit')
    assert spectrum_acquisition(restored.spectrum) == {'RG': None, 'NS': None}
    row = dict(spectrum_number='1', spectrum_id='synthetic',
               **{'integral__'+key: value for key, value in analysis.integrals.items()})
    out = tmp_path/'missing.csv'
    write_batch_csv(out, [row], recipe)
    with open_table(out) as stream:
        record = next(table_reader(stream))
    assert record['RG'] == record['NS'] == ''


@pytest.mark.parametrize('name', ['RG', 'NS'])
def test_acquisition_columns_cannot_collide_with_region_names(name):
    recipe = demo_session()
    recipe.integrals[0].name = name
    with pytest.raises(ValueError, match='зарезервированы'):
        recipe.validate()
