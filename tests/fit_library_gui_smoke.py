"""Exercise folder browsing, review and image export in real Tk workspaces."""
import shutil
import sys
import tempfile
import time
import tkinter as tk
from copy import deepcopy
from pathlib import Path

import numpy as np
from matplotlib.backend_bases import MouseEvent

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project))

from spintegrate.core import FitRegion, IntegrationRegion, Spectrum, analyze, save_analysis
from spintegrate.gui import SpintegrateApp
from test_pdata_direct import direct_recipe


def wait_until(root, done):
    deadline = time.monotonic() + 20
    while not done():
        root.update()
        if time.monotonic() > deadline:
            raise AssertionError('The visualization did not finish loading.')
        time.sleep(.02)
    root.update()


def click_plot(review, axis, ppm, *, dblclick=False):
    """Deliver a real Matplotlib click even with the Tk test window withdrawn."""
    review.canvas.draw()
    x, y = axis.transData.transform((ppm, sum(axis.get_ylim()) / 2.))
    event = MouseEvent('button_press_event', review.canvas, x, y, button=1, dblclick=dblclick)
    assert event.inaxes is axis
    review.canvas.callbacks.process(event.name, event)
    released = MouseEvent('button_release_event', review.canvas, x, y, button=1)
    review.canvas.callbacks.process(released.name, released)


def area_patch(axis, area):
    for patch in axis.patches:
        vertices = patch.get_patch_transform().transform(patch.get_path().vertices)
        bounds = vertices[:, 0]
        if np.allclose((min(bounds), max(bounds)), (area.low, area.high), atol=1e-8, rtol=0):
            return patch
    raise AssertionError(f'No span for {area.name}')


def check_direct_selection(review, analysis):
    first, narrow, other = review.recipe.integrals
    assert review.color_area.get() == first.name
    review.overview_ax.set_xlim(4.95, 2.75)
    review.detail_ax.set_xlim(3.8, 3.2)
    overview_zoom, detail_zoom = review.overview_ax.get_xlim(), review.detail_ax.get_xlim()

    click_plot(review, review.detail_ax, 3.5)
    assert review.color_area.get() == narrow.name
    assert review.detail_ax.get_xlim() == detail_zoom
    assert review.overview_ax.get_xlim() == overview_zoom
    summary = review.area_summary.get()
    for value in (narrow.name, f'{narrow.low:g}', f'{narrow.high:g}', 'Integral:',
                  f'{analysis.integrals[narrow.name]:.9g}', 'ppm'):
        assert value in summary, summary
    focused, plain = (area_patch(review.overview_ax, area) for area in (narrow, first))
    assert focused.get_facecolor()[3] > plain.get_facecolor()[3]
    assert focused.get_edgecolor()[3] > focused.get_facecolor()[3]
    fills = {artist.get_label(): artist for artist in review.detail_ax.collections}
    assert fills[narrow.name].get_facecolor()[0][3] > fills[first.name].get_facecolor()[0][3]
    traces = {line.get_label(): line for line in review.residual_ax.lines}
    assert traces[narrow.name].get_linewidth() > traces[first.name].get_linewidth()

    # Each of these real gestures reaches a different path in the viewer.
    click_plot(review, review.detail_ax, 3.5, dblclick=True)
    assert review.color_area.get() == narrow.name
    click_plot(review, review.residual_ax, 3.5)
    assert review.color_area.get() == first.name
    click_plot(review, review.overview_ax, 4.5)
    assert review.selected_region.get() == other.parent
    assert review.color_area.get() == other.name
    assert review.overview_ax.get_xlim() == overview_zoom
    other_parent = review.recipe.regions[1]
    assert review.detail_ax.get_xlim() == (other_parent.high, other_parent.low)

    review.toolbar.pan()
    try:
        click_plot(review, review.overview_ax, 3.7)
        assert review.color_area.get() == other.name
    finally:
        review.toolbar.pan()

    click_plot(review, review.overview_ax, 3.7)
    assert review.selected_region.get() == first.parent
    review.color_combo.set(narrow.name)
    review.color_combo.event_generate('<<ComboboxSelected>>')
    review.window.update()
    assert review.color_area.get() == narrow.name
    assert narrow.name in review.area_summary.get()
    assert review.analysis.integrals == analysis.integrals


def check_lorentz_selection(review):
    first, other = review.recipe.integrals
    assert review.analysis.method == 'lorentzian'
    ppm = (other.low + other.high) / 2.
    click_plot(review, review.overview_ax, ppm)
    assert review.selected_region.get() == other.parent
    assert review.color_area.get() == other.name
    assert other.name in review.area_summary.get()
    assert area_patch(review.detail_ax, other).get_facecolor()[3] > .20
    click_plot(review, review.overview_ax, (first.low + first.high) / 2.)
    assert review.color_area.get() == first.name


def main():
    with tempfile.TemporaryDirectory(prefix='spintegrate_library_') as directory:
        base = Path(directory)
        folder = base/'saved fits'
        (folder/'nested').mkdir(parents=True)
        legacy = project/'examples/demo_integrals.fits/000001.spfit'
        shutil.copyfile(legacy, folder/'000088.spfit')
        (folder/'corrupt.spfit').write_bytes(b'not a saved fit')
        x = np.linspace(2., 5., 101)
        y = np.full_like(x, -10.)
        source = base/'removed source'/'945'/'pdata'/'2'
        recipe = direct_recipe()
        recipe.processing.source_mode = 'pdata'
        recipe.regions.append(FitRegion('second', 4.1, 4.9, deepcopy(recipe.regions[0].baseline)))
        recipe.integrals.extend([IntegrationRegion('narrow', 'parent', 3.45, 3.55),
                                 IntegrationRegion('other', 'second', 4.3, 4.7)])
        spectrum = Spectrum(x, y, y.astype(complex), 400., 1200., str(source), (0., 0.), [], 'pdata',
                            {'acquisition': {'RG': 7.35, 'NS': 8}})
        analysis = analyze(spectrum, recipe)
        save_analysis(folder/'nested'/'spectrum_945.spfit', analysis, recipe)
        assert not source.exists()

        root = tk.Tk()
        root.withdraw()
        app = SpintegrateApp(root)
        errors = []
        root.report_callback_exception = lambda _type, exc, _traceback: errors.append(exc)
        app.error = lambda message: errors.append(message)
        try:
            tab = app.visualization_tab
            app.tabs.select(tab)
            assert app.tabs.tab(tab, 'text') == 'Визуализация'
            app.dialog = lambda *_args, **_kwargs: str(folder)
            tab.open_button.invoke()
            wait_until(root, lambda: 'fit_library_scan' not in app.jobs)
            assert len(tab.rows) == 2
            assert [r['spectrum_number'] for r in tab.rows.values() if r['readable']] == ['1']
            tab.recursive_button.invoke()
            wait_until(root, lambda: 'fit_library_scan' not in app.jobs)
            assert len(tab.rows) == 3
            corrupt = next(i for i, r in tab.rows.items() if not r['readable'])
            tab.tree.selection_set(corrupt)
            root.update()
            assert str(tab.review_button['state']) == 'disabled'
            target = next(i for i, r in tab.rows.items() if r['spectrum_number'] == '945')
            tab.tree.selection_set(target)
            root.update()
            assert 'RG: 7.35' in tab.details.get('1.0', 'end')
            assert 'NS: 8' in tab.details.get('1.0', 'end')
            assert tab.tree.set(target, 'area0') == ''  # legacy region missing from this recipe
            app.set_language('en')
            assert app.tabs.tab(tab, 'text') == 'Visualization'
            assert tab.tree.set(target, 'method') == 'Direct region integration'
            assert str(tab.review_button['state']) == 'normal'
            tab.review_button.invoke()
            wait_until(root, lambda: 'review' not in app.jobs)
            review = app.review_windows[-1]
            review.window.withdraw()
            assert review.window.title().endswith('945')
            assert review.analysis.integrals == analysis.integrals
            assert app.analysis is None   # archived review leaves the active spectrum alone
            active_recipe = deepcopy(app.session)
            check_direct_selection(review, analysis)
            assert app.session == active_recipe
            png = base/'archived.png'
            app.dialog = lambda *_args, **_kwargs: str(png)
            export = review.save_image()
            export.window.withdraw()
            export.save()
            assert png.read_bytes().startswith(b'\x89PNG\r\n\x1a\n')

            legacy_row = next(i for i, r in tab.rows.items() if r['spectrum_number'] == '1')
            tab.tree.selection_set(legacy_row)
            root.update()
            tab.review_button.invoke()
            wait_until(root, lambda: 'review' not in app.jobs)
            legacy_review = app.review_windows[-1]
            legacy_review.window.withdraw()
            check_lorentz_selection(legacy_review)

            child = app.open_source_window('pdata')
            child.root.withdraw()
            assert child.tabs.tab(child.visualization_tab, 'text') == 'Visualization'
            child.analysis, child.session = analysis, recipe
            proposed = []

            def save_dialog(_function, **options):
                proposed.append(options['initialfile'])
                return str(base/options['initialfile'])

            child.dialog = save_dialog
            child.save_single_fit()
            assert proposed == ['spectrum_945.spfit']
            assert (base/proposed[0]).is_file()
            assert not errors, errors
        finally:
            app.close()
    print('Folder scan, legacy + pdata, language, clickable integral areas, PNG, single filename: OK')


if __name__ == '__main__':
    main()
