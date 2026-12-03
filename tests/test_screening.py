"""Selection metrics share batch preprocessing and gate expensive region analysis."""
import copy
import csv
from spintegrate.table_io import open_table, table_reader
import json

import nmrglue as ng
import numpy as np
import pytest

import spintegrate.core as core
from spintegrate.core import (Session, ProcessingSettings, BaselineSettings, FitRegion, IntegrationRegion,
                             batch_analyze, load_analysis, load_source)
from spintegrate.phase_transfer import BatchPhaseSettings, process_for_batch
from spintegrate.screening import ScreeningSettings, receiver_gain, scan_spectra, screening_traces, screening_value
from test_pdata_direct import write_pdata_fixture


def series(directory, mode='pdata', shifts=(0., 0., 0.), baseline=0, heights=(1000.,-600.,300.)):
    paths=[]
    n=4096
    x=np.linspace(2,8,n,endpoint=False)
    backgrounds = np.broadcast_to(baseline, (len(heights),))
    for number,(height,gain,shift,background) in enumerate(zip(heights,(16.,64.,16.),shifts,backgrounds),10):
        ft=background+height*.012/(.012+1j*(x-5.-shift))
        if mode=='pdata':
            path=directory/str(number)/'pdata'/'1'
            write_pdata_fixture(path,values=np.round(ft.real*100),imaginary=np.round(ft.imag*100),
                                sf=400.,sw=2400.,offset=float(x[-1]),nc_proc=0)
            acq=path.parent.parent/'acqus'
        else:
            directory.mkdir(parents=True,exist_ok=True)
            path=directory/f'{number}.npz'
            np.savez(path,fid=ng.proc_base.ifft(ft),sf_mhz=400.,sw_hz=2400.,carrier_ppm=5.,RG=gain)
            acq=None
        if acq:
            ng.bruker.write_jcamp({'_coreheader':['##TITLE= Screening fixture'],'_comments':[], 'RG':gain},str(acq))
        paths.append(path)
    s=Session(analysis_method='direct',processing=ProcessingSettings(source_mode=mode,phase='none',lb_hz=0.),
              regions=[FitRegion('signal',4.5,5.5,BaselineSettings(method='none'))],
              integrals=[IntegrationRegion('area','signal',4.8,5.2)])
    return paths,s


@pytest.mark.parametrize('mode',['raw','pdata'])
@pytest.mark.parametrize('metric',['rg','abs_integral','signal'])
def test_metrics_gate_region_analysis_and_keep_original_ids(tmp_path,monkeypatch,mode,metric):
    paths,s=series(tmp_path/'series',mode)
    # A fixed total P0=180 flips both signs. Both scan and batch must use it.
    s.batch_phase=BatchPhaseSettings('fixed',True,180.,0.,'chosen',mode)
    if metric=='rg':
        s.screening=ScreeningSettings(True,metric,64.,64.)
    elif metric=='signal':
        s.screening=ScreeningSettings(True,metric,0.,None,5.)
    else:
        s.screening=ScreeningSettings(False,metric)
        initial,_=scan_spectra(paths[0].parents[2] if mode=='pdata' else paths[0].parent,s)
        middle=initial[1]['value']
        s.screening=ScreeningSettings(True,metric,middle*.99,middle*1.01)
    root=paths[0].parents[2] if mode=='pdata' else paths[0].parent
    before=copy.deepcopy(s)
    original=core.analyze
    calls=[]
    def spy(spectrum,session,*args):
        calls.append(spectrum.source)
        return original(spectrum,session,*args)
    monkeypatch.setattr(core,'analyze',spy)
    preview,stopped=scan_spectra(root,s)
    assert not stopped and len(preview)==3
    assert [r['spectrum_number'] for r in preview if r['passed']]==['11']
    assert calls==[]  # screening never fits or integrates requested areas
    rows,stopped=batch_analyze(root,s,tmp_path/'selected.csv')
    assert not stopped and len(rows)==1 and rows[0]['spectrum_number']=='11'
    assert rows[0]['sequence_index']==2
    assert len(calls)==1
    assert s==before
    details=json.loads((tmp_path/'selected.diagnostics.json').read_text())
    assert details['screening']['selected']==1 and details['screening']['excluded']==2
    assert len(details['screening']['candidates'])==3
    assert rows[0]['screening_value']==pytest.approx(preview[1]['value'])
    assert Session.load(tmp_path/'selected.settings.json').screening==s.screening
    fit,_=load_analysis(rows[0]['fit_file'])
    assert fit.spectrum.phases==(180.,0.)
    assert rows[0]['integral__area']>0
    with open_table(tmp_path/'selected.csv') as f:
        assert len(list(table_reader(f)))==1


def test_abs_metric_uses_complex_magnitude_and_ppm_not_real_or_point_sum(tmp_path):
    paths,s=series(tmp_path/'series')
    source=load_source(paths[0],s.processing)
    s.screening=ScreeningSettings(metric='abs_integral')
    result=screening_value(paths[0],source,s)
    expected=np.trapezoid(np.abs(source.complex_spectrum),source.ppm)
    assert result==pytest.approx(expected)
    assert result>np.trapezoid(np.abs(source.intensity),source.ppm)*1.5
    assert result!=pytest.approx(np.abs(source.complex_spectrum).sum())


def test_abs_metric_never_invents_an_imaginary_pdata_channel(tmp_path):
    paths,s=series(tmp_path/'series')
    (paths[0]/'1i').unlink()
    s.screening=ScreeningSettings(metric='abs_integral')
    rows,_=scan_spectra(tmp_path/'series',s)
    assert rows[0]['value'] is None and '1i' in rows[0]['error']
    assert all(r['value'] is not None for r in rows[1:])


@pytest.mark.parametrize('method',['lorentzian','lorentzian_manual'])
def test_only_selected_spectrum_reaches_lorentzian_fit(tmp_path,monkeypatch,method):
    paths,s=series(tmp_path/'series')
    s.analysis_method=method
    s.fit.signed=True
    s.fit.threshold=10000.
    s.regions[0].manual_peaks=[5.]
    s.screening=ScreeningSettings(True,'rg',16,16)
    # Manual mode aligns automatically. Use a permissive threshold for its noisy opposite-sign input.
    s.alignment.min_correlation=.01
    original=core.fit_region
    fitted=[]
    def spy(spectrum,*args):
        fitted.append(spectrum.source)
        return original(spectrum,*args)
    monkeypatch.setattr(core,'fit_region',spy)
    rows,_=batch_analyze(tmp_path/'series',s,tmp_path/'fit.csv')
    assert [r['spectrum_number'] for r in rows]==['10','12']
    assert len(fitted)==2 and all('11/pdata' not in value.replace('\\','/') for value in fitted)


def test_signal_uses_interpolation_and_fresh_local_baseline(tmp_path,monkeypatch):
    paths,s=series(tmp_path/'series',baseline=50.)
    s.screening=ScreeningSettings(True,'signal',signal_ppm=5.00037)
    s.regions[0].baseline.method='asls'
    calls=[]
    def fake_baseline(x,y,b):
        calls.append(y.copy())
        assert x[0]==4.5 and x[-1]==5.5
        return y-5000.,np.full_like(y,5000.),[]
    monkeypatch.setattr(core,'baseline_correct',fake_baseline)
    rows,_=scan_spectra(paths[0].parents[2],s)
    assert len(calls)==3
    for path,row in zip(paths,rows):
        spectrum=process_for_batch(load_source(path,s.processing),s)
        expected=np.interp(s.screening.signal_ppm,spectrum.ppm,spectrum.intensity)-5000
        assert row['value']==pytest.approx(expected)


@pytest.mark.parametrize('alignment_mode',['global','regions'])
def test_screening_and_analysis_share_alignment_even_if_first_reference_is_excluded(tmp_path,alignment_mode):
    paths,s=series(tmp_path/'series',shifts=(0.,.025,-.02))
    s.alignment.enabled=True
    s.alignment.mode=alignment_mode
    s.alignment.min_correlation=.1
    # Same sign for alignment: change second pdata to positive while keeping RG=64.
    source=core.load_pdata(paths[1])
    dic=source.processing_metadata['procs']
    ng.bruker.write_pdata(str(paths[1]),{'procs':dic},-source.intensity[::-1],scale_data=True,write_procs=True,overwrite=True)
    s.screening=ScreeningSettings(True,'rg',64,64)
    preview,_=scan_spectra(paths[0].parents[2],s)
    rows,_=batch_analyze(paths[0].parents[2],s,tmp_path/'aligned.csv')
    assert len(rows)==1 and rows[0]['spectrum_number']=='11'
    assert rows[0]['alignment_reference']=='10/pdata/1'
    assert rows[0]['alignment_reference_source']==str(paths[0].resolve())
    assert preview[1]['passed']


def test_missing_rg_and_bad_source_are_excluded_not_zero_or_fitted(tmp_path,monkeypatch):
    paths,s=series(tmp_path/'series')
    (paths[1].parent.parent/'acqus').unlink()
    s.screening=ScreeningSettings(True,'rg',0,None)
    original=core.analyze
    calls=[]
    def spy(*args):
        calls.append(1)
        return original(*args)
    monkeypatch.setattr(core,'analyze',spy)
    preview,_=scan_spectra(paths[0].parents[2],s)
    assert preview[1]['value'] is None and preview[1]['error'] and not preview[1]['passed']
    rows,_=batch_analyze(paths[0].parents[2],s,tmp_path/'result.csv')
    assert len(rows)==2 and len(calls)==2
    assert [r['spectrum_number'] for r in rows]==['10','12']
    d=json.loads((tmp_path/'result.diagnostics.json').read_text())
    assert d['screening']['candidates'][1]['error']


def test_no_selected_spectra_writes_header_and_diagnostics_without_region_analysis(tmp_path,monkeypatch):
    paths,s=series(tmp_path/'series')
    s.screening=ScreeningSettings(True,'rg',1000,2000)
    monkeypatch.setattr(core,'analyze',lambda *_:pytest.fail('Rejected spectrum reached analysis'))
    rows,_=batch_analyze(paths[0].parents[2],s,tmp_path/'empty.csv')
    assert rows==[]
    with open_table(tmp_path/'empty.csv') as stream:
        reader = table_reader(stream)
        assert reader.fieldnames == ['spectrum_number', 'spectrum_id', 'RG', 'NS', 'area']
        assert list(reader) == []
    assert not list((tmp_path/'empty.fits').iterdir())


def test_rules_recalculate_on_a_second_dataset_and_roundtrip_legacy_json(tmp_path):
    paths,s=series(tmp_path/'a')
    s.screening=ScreeningSettings(True,'rg',64,64)
    s.save(tmp_path/'recipe.json')
    loaded=Session.load(tmp_path/'recipe.json')
    other,_=series(tmp_path/'b')
    acq=other[1].parent.parent/'acqus'
    acq.write_text('##TITLE= Modified gain\n##$RG= 128\n##END=\n',encoding='utf8')
    rows,_=scan_spectra(tmp_path/'b',loaded)
    assert not any(r['passed'] for r in rows)
    old=json.loads((tmp_path/'recipe.json').read_text())
    old.pop('screening')
    assert not Session.from_dict(old).screening.enabled


def test_cancelled_scan_is_partial_and_does_not_touch_input(tmp_path):
    paths,s=series(tmp_path/'a')
    calls=[]
    rows,stopped=scan_spectra(tmp_path/'a',s,progress=lambda *_:calls.append(1),cancelled=lambda:len(calls)==1)
    assert stopped and len(rows)==1


@pytest.mark.parametrize('settings',[
    ScreeningSettings(metric='bad'),ScreeningSettings(low=10,high=1),
    ScreeningSettings(enabled=True,metric='signal'),ScreeningSettings(low=float('nan')),
    ScreeningSettings(signal_ppm=float('inf')),ScreeningSettings(low=True)])
def test_invalid_rules_rejected(settings):
    with pytest.raises(ValueError):settings.validate()


def test_inclusive_bounds_and_unbounded_sides():
    s=ScreeningSettings(low=-10,high=0)
    assert s.accepts(-10) and s.accepts(0) and not s.accepts(.001)
    assert not s.accepts(float('nan'))
    assert ScreeningSettings().accepts(-1e100)


@pytest.mark.parametrize('mode',['raw','pdata'])
@pytest.mark.parametrize('metric',['rg','signal'])
@pytest.mark.parametrize('manual',[False,True])
def test_rg_and_point_metrics_never_align_even_with_manual_fitting_and_checked_flag(tmp_path,monkeypatch,mode,metric,manual):
    paths,s=series(tmp_path/'series',mode)
    s.alignment.enabled=True
    if manual:s.analysis_method='lorentzian_manual'
    s.screening=ScreeningSettings(metric=metric,signal_ppm=5.)
    monkeypatch.setattr(core,'align_spectrum',lambda *_a,**_k:pytest.fail('Screening called alignment'))
    monkeypatch.setattr(core,'align_regions',lambda *_a,**_k:pytest.fail('Screening called regional alignment'))
    rows,_=scan_spectra(tmp_path/'series',s)
    assert len(rows)==3 and all(not r['error'] and r['value'] is not None for r in rows)
    assert s.alignment.enabled


@pytest.mark.parametrize('mode',['raw','pdata'])
@pytest.mark.parametrize('use_abs',[False,True])
def test_integral_window_follows_saved_ppm_bounds_and_optional_alignment(tmp_path,mode,use_abs):
    paths,s=series(tmp_path/'series',mode,shifts=(0.,.025,-.02),heights=(1000.,600.,300.))
    s.screening=ScreeningSettings(True,'abs_integral',integral_low_ppm=4.98,integral_high_ppm=5.02,integral_abs=use_abs)
    unaligned,_=scan_spectra(tmp_path/'series',s)
    for path,row in zip(paths,unaligned):
        sp=process_for_batch(load_source(path,s.processing),s)
        y=np.abs(sp.complex_spectrum) if use_abs else sp.intensity
        assert row['value']==pytest.approx(core.integrate_region(sp.ppm,y,4.98,5.02))
    s.alignment.enabled=True
    aligned,_=scan_spectra(tmp_path/'series',s)
    assert all(not r['error'] for r in aligned),aligned
    assert aligned[1]['value']/aligned[0]['value']==pytest.approx(.6,abs=.006)
    assert aligned[2]['value']/aligned[0]['value']==pytest.approx(.3,abs=.006)
    assert abs(unaligned[1]['value']/unaligned[0]['value']-.6)>.1
    rows,_=batch_analyze(tmp_path/'series',s,tmp_path/'aligned_integral.csv')
    np.testing.assert_allclose([r['screening_value'] for r in rows],[r['value'] for r in aligned])
    saved=Session.load(tmp_path/'aligned_integral.settings.json')
    assert saved.screening==s.screening


def test_signed_integral_supports_real_only_pdata_and_recalculates_local_baseline(tmp_path,monkeypatch):
    paths,s=series(tmp_path/'series',baseline=50.)
    for p in paths:(p/'1i').unlink()
    s.screening=ScreeningSettings(True,'abs_integral',integral_low_ppm=4.8,integral_high_ppm=5.2,integral_abs=False)
    s.regions[0].baseline.method='asls'
    calls=[]
    def baseline(x,y,_):
        calls.append(1)
        return y-5000,np.full_like(y,5000),[]
    monkeypatch.setattr(core,'baseline_correct',baseline)
    rows,_=scan_spectra(tmp_path/'series',s)
    assert len(calls)==3
    assert rows[0]['value']>0>rows[1]['value'] and rows[2]['value']>0
    for path,row in zip(paths,rows):
        sp=core.load_pdata(path)
        assert row['value']==pytest.approx(core.integrate_region(sp.ppm,sp.intensity-5000,4.8,5.2))


@pytest.mark.parametrize('source_mode', ['raw', 'pdata'])
@pytest.mark.parametrize('metric', ['signal', 'signed', 'abs'])
def test_express_metrics_use_saved_phase_and_fresh_recipe_baseline(tmp_path, source_mode, metric):
    root = tmp_path/'series'
    paths, recipe = series(root, mode=source_mode, baseline=[50., 110., 250.])
    recipe.batch_phase = BatchPhaseSettings('fixed', True, 60., 90., 'chosen', source_mode)
    recipe.regions[0].baseline = BaselineSettings(method='interp_pts', parameters={'anchor_ppm': [4.61, 5.37]})
    recipe.screening = ScreeningSettings(True, 'signal' if metric == 'signal' else 'abs_integral',
                                         signal_ppm=5., integral_abs=metric == 'abs',
                                         integral_low_ppm=4.84, integral_high_ppm=5.16)
    recipe_path = tmp_path/'recipe.json'
    recipe.save(recipe_path)
    recipe = Session.load(recipe_path)
    checked,_ = scan_spectra(root, recipe)
    assert all(row['passed'] for row in checked), checked
    batch,_ = batch_analyze(root, recipe, tmp_path/'areas.csv')
    lines = []
    for path, scanned, exported in zip(paths, checked, batch, strict=True):
        spectrum = process_for_batch(load_source(path, recipe.processing), recipe)
        assert spectrum.phases == (60., 90.)
        expected = core.direct_region(spectrum, recipe.regions[0])
        lines.append(expected.baseline)
        if metric == 'signal':
            target = np.interp(5., expected.x, expected.corrected)
        else:
            y = expected.corrected
            if metric == 'abs':
                y = np.hypot(y, np.interp(expected.x, spectrum.ppm, spectrum.complex_spectrum.imag))
            target = core.integrate_region(expected.x, y, 4.84, 5.16)
        assert scanned['value'] == pytest.approx(target)
        assert exported['screening_value'] == pytest.approx(target)
    assert not np.allclose(lines[0], lines[1]) and not np.allclose(lines[1], lines[2])


def test_wide_integral_applies_regions_and_keeps_uncorrected_gaps():
    x = np.linspace(0., 10., 101)
    y = 20. + 2.*x
    ft = y + 3j
    spectrum = core.Spectrum(x, y, ft, 400., 4000., 'example', (0., 0.), [])
    baseline = BaselineSettings(method='interp_pts')
    recipe = Session(analysis_method='direct', regions=[FitRegion('left', 2., 5., baseline),
                     FitRegion('right', 4., 7., baseline),
                     FitRegion('narrow', 4.2, 4.8, BaselineSettings(method='none'))])
    gaps = [(1., 2.), (4.2, 4.8), (7., 9.)]
    recipe.screening = ScreeningSettings(metric='abs_integral', integral_low_ppm=1., integral_high_ppm=9.,
                                         integral_abs=False)
    expected_signed = sum(core.integrate_region(x, y, a, b) for a, b in gaps)
    assert screening_value(None, spectrum, recipe) == pytest.approx(expected_signed)
    recipe.screening.integral_abs = True
    expected_abs = sum(core.integrate_region(x, np.abs(ft), a, b) for a, b in gaps) + 3 * (5. - .6)
    assert screening_value(None, spectrum, recipe) == pytest.approx(expected_abs)


def test_preview_and_metric_share_corrected_abs_when_recipe_uses_magnitude():
    x = np.linspace(0., 10., 101)
    ft = 20. + 2.*x + 0j
    spectrum = core.Spectrum(x, np.abs(ft), ft, 400., 4000., 'example', (0., 0.), [])
    recipe = Session(analysis_method='direct', processing=ProcessingSettings(phase='abs'),
                     regions=[FitRegion('signal', 2., 7., BaselineSettings(method='interp_pts'))],
                     screening=ScreeningSettings(metric='abs_integral',
                                                 integral_low_ppm=3., integral_high_ppm=6.))
    traces, warnings = screening_traces(spectrum, recipe, 3., 6., include_abs=True, preview=True)
    assert not warnings and len(traces) == 1
    points, signed, absolute = traces[0]
    np.testing.assert_allclose(signed, 0., atol=1e-13)
    np.testing.assert_allclose(absolute, np.abs(signed))
    assert screening_value(None, spectrum, recipe) == pytest.approx(np.trapezoid(absolute, points))


@pytest.mark.parametrize('rule',[
    ScreeningSettings(metric='abs_integral',integral_low_ppm=4),
    ScreeningSettings(metric='abs_integral',integral_low_ppm=6,integral_high_ppm=4),
    ScreeningSettings(integral_abs=1),ScreeningSettings(integral_low_ppm=float('nan'))])
def test_invalid_integral_window_rejected(rule):
    with pytest.raises(ValueError):rule.validate()
