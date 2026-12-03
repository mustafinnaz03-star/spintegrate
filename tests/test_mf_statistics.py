import json

import numpy as np
import pytest
from matplotlib.cbook import boxplot_stats

from spintegrate.mf_formulas import MFFormula, column_alias, compile_formula
from spintegrate.mf_statistics import MFRegion, build_series, region_samples, summarize, summarize_regions, write_statistics
from spintegrate.table_io import open_table, table_number, table_reader


def archive(number, integrals, method='direct', readable=True):
    return {'spectrum_number': number, 'integrals': integrals,
            'analysis_method': method, 'readable': readable}


def test_named_formulas_keep_archive_identity_and_propagate_invalid_values():
    rows = [archive('30', {'area 1': 8., 'area 2': 4.}),
            archive('10', {'area 1': 6., 'area 2': 2.}),
            archive('10', {'area 1': 20., 'area 2': 5.}),
            archive('10', {'area 1': 50.}),
            archive('10', {'area 1': 12., 'area 2': 0.}),
            archive('20', {'area 2': 3.})]
    formulas = (MFFormula('Ratio', '=A/B'), MFFormula('Scaled ratio', 'C*1,5'),
                MFFormula('Check', '(A/B)^0'))
    series, _ = build_series(rows, 'direct', ('Scaled ratio', 'Check'),
                             source_columns=('area 1', 'area 2'), formulas=formulas)
    assert series['Scaled ratio'].number.tolist() == [10., 10., 30.]
    assert series['Scaled ratio'].value.tolist() == [4.5, 6., 3.]
    assert series['Check'].number.tolist() == [10., 10., 30.]
    assert series['Check'].value.tolist() == [1., 1., 1.]
    assert [column_alias(i) for i in (0, 25, 26, 27, 701, 702)] == ['A', 'Z', 'AA', 'AB', 'ZZ', 'AAA']


@pytest.mark.parametrize('expression', ['A.real', 'unknown(A)', 'A[0]', 'C+A', 'True+A', '12'])
def test_formula_rejects_unsupported_syntax_or_unknown_columns(expression):
    with pytest.raises(ValueError):
        compile_formula(expression, ('A', 'B'))


def test_select_by_actual_number_and_value_then_pool_only_requested_columns():
    records = [archive('120', {'A': 2., 'B': -20., 'C': -7.}),
               archive('17', {'A': -3., 'B': 5., 'C': -7.}),
               archive('21', {'A': np.nan, 'B': 6., 'C': -7.}),
               archive('21', {'A': -3., 'B': 8., 'C': -7.}),
               archive('22', {'A': 2.}), archive('no number', {'A': 3.}),
               archive('20', {'A': -1.}, 'lorentzian'), archive('19', {'A': -1.}, readable=False)]
    series, excluded = build_series(records, 'direct', ('A', 'B', 'C'))
    assert excluded == 1
    assert series['A'].number.tolist() == [17, 21, 22, 120]
    bounds = (17., 22., -3., 6.)
    single = MFRegion(1, 42., bounds, 'single', ('B',))
    group = MFRegion(2, 42., bounds, 'group', ('A', 'B'))
    all_points = MFRegion(3, 9.5, (17., 22., -7., 6.), 'all', ('A', 'B', 'C'))
    assert region_samples(series, single).tolist() == [5., 6.]
    assert region_samples(series, group).tolist() == [-3., -3., 2., 5., 6.]
    assert region_samples(series, all_points).tolist() == [-3., -3., 2., 5., 6., -7., -7., -7.]
    assert summarize(region_samples(series, all_points))['count'] == 8


def test_separate_boxes_use_only_each_columns_points_in_the_same_rectangle(tmp_path):
    rows = [archive('8', {'A': -7., 'B': 2., 'C': 50.}),
            archive('10', {'A': -3., 'B': 5., 'C': 60.}),
            archive('12', {'A': -1., 'B': 8.}), archive('13', {'A': -3., 'B': 2.})]
    series, _ = build_series(rows, 'direct', ('A', 'B', 'C'))
    region = MFRegion(1, 70., (8., 12., -3., 5.), 'by_column', ('A', 'B', 'C'))
    reports = summarize_regions(series, [region])
    assert [box.columns for box, _ in reports] == [('A',), ('B',)]
    assert [stats['median'] for _, stats in reports] == [-2., 3.5]
    assert [stats['count'] for _, stats in reports] == [2, 2]
    path = tmp_path/'boxes.csv'
    write_statistics(path, tmp_path, 'direct', reports)
    with open_table(path) as stream:
        exported = list(table_reader(stream))
    assert [json.loads(row['integral_columns']) for row in exported] == [['A'], ['B']]
    assert all(row['region_number'] == '1' and row['point_filter'] == 'by_column' for row in exported)
    assert [table_number(row['median']) for row in exported] == [-2., 3.5]


@pytest.mark.parametrize('values', [[-9., -4., -3., 0., 1., 4., 30.], [5.], [2., 2., 2., 2., 2., 9.], [0., 0., 9.]])
def test_box_statistics_match_matplotlib_tukey_whiskers(values, tmp_path):
    sample = np.array(values)
    stats = summarize(sample)
    ref, = boxplot_stats(sample)
    for key, mpl_key in [('mean','mean'), ('median','med'), ('q1','q1'), ('q3','q3'), ('iqr','iqr'),
                         ('whisker_low','whislo'), ('whisker_high','whishi')]:
        assert stats[key] == pytest.approx(ref[mpl_key])
    np.testing.assert_allclose(np.sort(stats['outlier_values']), np.sort(ref['fliers']))
    path = tmp_path/'statistics.csv'
    region = MFRegion(2, 1.5, (10., 100., -100., 100.), 'single', ('Сигнал, 2',))
    write_statistics(path, tmp_path, 'direct', [(region, stats)])
    assert path.read_bytes().startswith(b'\xff\xfe')
    with open_table(path) as stream:
        row, = list(table_reader(stream))
    assert json.loads(row['integral_columns']) == ['Сигнал, 2']
    assert row['region_number'] == '2' and table_number(row['region_value']) == 1.5
    assert int(row['count']) == len(values)
    assert table_number(row['median']) == ref['med']
    assert json.loads(row['outlier_values']) == stats['outlier_values']
    if len(sample) == 1:
        assert row['std_sample'] == row['sem'] == ''
    else:
        assert table_number(row['std_sample']) == pytest.approx(np.std(sample, ddof=1))
