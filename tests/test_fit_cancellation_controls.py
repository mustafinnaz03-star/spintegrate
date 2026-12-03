import numpy as np
import pytest

from spintegrate.core import (BaselineSettings, FitRegion, IntegrationRegion, Session,
                             Spectrum, analyze, batch_analyze, load_analysis,
                             load_batch_results, lorentzian, save_analysis)


def make_case(amplitudes, centers, width=.02):
    x = np.linspace(.75, 1.65, 1801)
    data = lorentzian(x[:, None], np.array(centers), width, np.array(amplitudes)).sum(axis=1)
    spectrum = Spectrum(x, data, data.astype(complex), 400., 360., 'synthetic', (0., 0.), [])
    recipe = Session(analysis_method='lorentzian_manual')
    recipe.fit.signed = True
    recipe.fit.center_tolerance_ppm = 1e-5
    recipe.fit.min_width_hz = 15.99
    recipe.fit.max_width_hz = 16.01
    recipe.fit.initial_width_hz = 16.
    recipe.fit.restarts = 1
    recipe.regions = [FitRegion('fit', .8, 1.6, BaselineSettings(method='none'), centers)]
    recipe.integrals = [IntegrationRegion('left', 'fit', .98, 1.002),
                        IntegrationRegion('right', 'fit', 1.002, 1.02),
                        IntegrationRegion('isolated', 'fit', 1.4, 1.55)]
    return spectrum, recipe


def test_signed_fit_keeps_real_negative_signal_in_both_modes():
    spectrum, recipe = make_case([-120., 170.], [1., 1.5])
    recipe.fit.threshold = 50.
    for mode in ('lorentzian_manual', 'lorentzian'):
        recipe.analysis_method = mode
        result = analyze(spectrum, recipe)
        fit = result.results['fit']
        assert fit.success
        assert fit.diagnostics['locked_peak_signs'] == [-1, 1]
        assert result.integrals['left'] == pytest.approx(-2.4, abs=.002)
        assert result.integrals['isolated'] == pytest.approx(3.4, abs=.002)


def test_false_opposite_sign_and_affected_integrals(tmp_path):
    spectrum, recipe = make_case([1000., -950., 900.], [1., 1.004, 1.5])
    locked = analyze(spectrum, recipe)
    fit = locked.results['fit']
    assert fit.success
    assert fit.diagnostics['locked_peak_signs'] == [1, 1, 1]
    assert np.all(fit.amplitudes >= 0)

    recipe.fit.keep_peak_signs = False
    flagged = analyze(spectrum, recipe)
    fit = flagged.results['fit']
    assert fit.success
    assert fit.diagnostics['cancellation_pairs'][0]['cancellation'] > .7
    assert fit.diagnostics['cancellation_fraction'] < .7
    assert flagged.status == 'warning'
    assert fit.diagnostics['unreliable_integrals'] == ['left', 'right']
    assert np.isnan(flagged.integrals['left']) and np.isnan(flagged.integrals['right'])
    assert flagged.integrals['isolated'] == pytest.approx(18., abs=.01)

    path = tmp_path/'fit.spfit'
    save_analysis(path, flagged, recipe)
    restored, saved = load_analysis(path)
    assert np.isnan(restored.integrals['left'])
    assert saved.fit.reject_cancelled_integrals and not saved.fit.keep_peak_signs

    # Send the same line shape through the usual raw batch and CSV reopening path.
    recipe.processing.lb_hz = 0.
    n_points = len(spectrum.ppm)
    fid = np.fft.ifft(np.fft.ifftshift(spectrum.complex_spectrum))
    np.savez(tmp_path/'1.npz', fid=fid, sf_mhz=spectrum.sf_mhz,
             sw_hz=n_points*(spectrum.ppm[1]-spectrum.ppm[0])*spectrum.sf_mhz,
             carrier_ppm=spectrum.ppm[n_points//2])
    table = tmp_path/'series.csv'
    rows, stopped = batch_analyze(tmp_path, recipe, table)
    assert not stopped and rows[0]['status'] == 'warning'
    reopened, _ = load_batch_results(table)
    assert np.isnan(reopened[0]['integral__left'])
    assert np.isnan(reopened[0]['integral__right'])
    assert reopened[0]['integral__isolated'] == pytest.approx(18., abs=.01)

    recipe.fit.reject_cancelled_integrals = False
    unguarded = analyze(spectrum, recipe)
    assert unguarded.integrals['left'] == pytest.approx(20., rel=.005)
    assert unguarded.integrals['right'] == pytest.approx(-19., rel=.005)
