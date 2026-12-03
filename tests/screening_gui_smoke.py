"""Exercise real plot selection events and filtered raw/pdata batch runs."""
import sys
import tempfile
import time
import tkinter as tk
from pathlib import Path

import numpy as np
from matplotlib.backend_bases import MouseEvent

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project))
from spintegrate.core import BaselineSettings, Session, direct_region
from spintegrate.gui import SpintegrateApp
from spintegrate.phase_transfer import BatchPhaseSettings
from test_screening import series


def main():
    root=tk.Tk()
    root.withdraw()
    app=SpintegrateApp(root)
    errors=[]
    root.report_callback_exception=lambda _kind,exc,_tb: errors.append(exc)
    def fail(message):raise AssertionError(message)
    app.error=fail
    def settle(workspace):
        until=time.monotonic()+40
        while time.monotonic()<until:
            root.update()
            assert not errors,errors
            if not workspace.jobs and not workspace.preview_timer and not workspace.pending_preview:
                root.update()
                return
            time.sleep(.01)
        raise AssertionError(list(workspace.jobs))
    def click(window,x):
        window.canvas.draw()
        y=np.mean(window.preview_ax.get_ylim())
        px,py=window.preview_ax.transData.transform((x,y))
        event=MouseEvent('button_press_event',window.canvas,px,py,button=1)
        window.canvas.callbacks.process('button_press_event',event)
    def drag_y(window,low,high):
        window.canvas.draw()
        x=np.mean(window.metric_ax.get_xlim())
        for event_name,y in [('button_press_event',low),('motion_notify_event',high),('button_release_event',high)]:
            px,py=window.metric_ax.transData.transform((x,y))
            event=MouseEvent(event_name,window.canvas,px,py,button=1)
            window.canvas.callbacks.process(event_name,event)
        root.update()
    def wheel(window,axis,key=''):
        window.canvas.draw()
        px,py=axis.transData.transform((np.mean(axis.get_xlim()),np.mean(axis.get_ylim())))
        event=MouseEvent('scroll_event',window.canvas,px,py,button='up',step=1,key=key)
        window.canvas.callbacks.process('scroll_event',event)
        root.update()
    def drag_x(window,low,high):
        window.canvas.draw()
        y=np.mean(window.preview_ax.get_ylim())
        for event_name,x in [('button_press_event',low),('motion_notify_event',high),('button_release_event',high)]:
            px,py=window.preview_ax.transData.transform((x,y))
            event=MouseEvent(event_name,window.canvas,px,py,button=1)
            window.canvas.callbacks.process(event_name,event)
        root.update()
    child=None
    try:
        child=app.open_source_window('pdata')
        child.root.withdraw()
        child.error=fail
        with tempfile.TemporaryDirectory(prefix='spintegrate_screening_') as folder:
            base=Path(folder)
            for workspace in (app,child):
                dataset=base/f'series_{workspace.source_mode}'
                paths,recipe=series(dataset,workspace.source_mode)
                workspace.apply_recipe(recipe)
                workspace.batch_root.set(str(dataset))
                workspace.set_language('en')
                settle(workspace)
                workspace.alignment_controls.vars['enabled'].set(True)
                workspace.open_screening()
                window=workspace.screening_window
                settle(workspace)
                assert len(window.paths)==3 and window.preview_spectrum is not None
                assert window.metric.get()=='Receiver gain RG'
                window.metric.set('Selected signal intensity')
                window.ppm.set('unfinished')
                window.metric.set('Receiver gain RG')
                # Opposite-sign spectra have poor alignment correlation, but preview must still work.
                original_y=np.ptp(window.preview_ax.get_ylim())
                original_x=np.ptp(window.preview_ax.get_xlim())
                wheel(window,window.preview_ax)
                wheel(window,window.preview_ax,'ctrl')
                assert np.ptp(window.preview_ax.get_ylim())<original_y
                assert np.ptp(window.preview_ax.get_xlim())<original_x
                zoom_x,zoom_y=window.preview_ax.get_xlim(),window.preview_ax.get_ylim()
                window.browse(1)
                settle(workspace)
                assert window.preview_spectrum.intensity.min()<0
                assert window.preview_ax.get_xlim()==zoom_x and window.preview_ax.get_ylim()==zoom_y
                assert window.preview_ax.get_ylim()[0]<window.preview_spectrum.intensity.min()
                observed=window.preview_spectrum.intensity.copy()
                window.normalize.set(True)
                window.draw_preview(reset_y=True)
                assert np.nanmax(np.abs(window.preview_ax.lines[0].get_ydata()))==1.
                np.testing.assert_array_equal(window.preview_spectrum.intensity,observed)
                window.normalize.set(False)
                window.draw_preview(reset_y=True)
                window.browse(-1)
                settle(workspace)
                window.calculate()
                settle(workspace)
                assert [r['value'] for r in window.rows]==[16.,64.,16.]
                metric_y=np.ptp(window.metric_ax.get_ylim())
                metric_x=np.ptp(window.metric_ax.get_xlim())
                wheel(window,window.metric_ax)
                wheel(window,window.metric_ax,'ctrl')
                assert np.ptp(window.metric_ax.get_ylim())<metric_y
                assert np.ptp(window.metric_ax.get_xlim())<metric_x
                window.reset()
                # Genuine vertical drag selects the middle point, not a horizontal x range.
                drag_y(window,62.,65.)
                rule=window.rule()
                assert 60<rule.low<64<rule.high<67,(rule.low,rule.high)
                assert 'Selected: 1 of 3' in window.summary.get()
                workspace.set_language('ru')
                assert window.metric.get()=='RG приёмника'
                assert 'Выбрано: 1 из 3' in window.summary.get()
                workspace.alignment_controls.vars['enabled'].set(False)
                window.apply()
                assert window.closed and workspace.batch_recipe.screening.enabled
                workspace.read_settings().save(base/f'{workspace.source_mode}.json')
                restored=Session.load(base/f'{workspace.source_mode}.json')
                assert restored.screening==workspace.batch_recipe.screening
                workspace.batch_output.set(str(base/f'{workspace.source_mode}_rg.csv'))
                workspace.run_batch()
                settle(workspace)
                assert len(workspace.batch_rows)==1,workspace.batch_rows
                assert workspace.batch_rows[0]['spectrum_number']=='11'
                assert workspace.batch_rows[0]['integral__area']<0
                assert len(workspace.batch_tree.get_children())==1

                # Separate processed-spectrum preview selects the ppm with a real plot click.
                workspace.open_screening()
                window=workspace.screening_window
                settle(workspace)
                window.metric.set('Интенсивность выбранного сигнала')
                click(window,5.)
                assert float(window.ppm.get())==5.
                window.calculate()
                settle(workspace)
                values=[r['value'] for r in window.rows]
                assert values[0]>0>values[1] and values[2]>0
                window.low.set(str(values[1]*1.1))
                window.high.set('-1')
                assert 'Выбрано: 1 из 3' in window.summary.get()
                window.apply()
                workspace.batch_output.set(str(base/f'{workspace.source_mode}_signal.csv'))
                workspace.run_batch()
                settle(workspace)
                assert len(workspace.batch_rows)==1 and workspace.batch_rows[0]['spectrum_number']=='11'

                workspace.open_screening()
                window=workspace.screening_window
                settle(workspace)
                window.metric.set('Интеграл выбранной области')
                window.preview_ax.set_xlim(5.3,4.7)
                drag_x(window,4.8,5.2)
                assert abs(window.rule().integral_low_ppm-4.8)<1e-7
                assert abs(window.rule().integral_high_ppm-5.2)<1e-7
                window.calculate()
                settle(workspace)
                assert all(r['value']>0 for r in window.rows)
                window.select_range(window.rows[1]['value']*.99,window.rows[1]['value']*1.01)
                assert 'Выбрано: 1 из 3' in window.summary.get()
                window.integral_abs.set(False)
                window.calculate()
                settle(workspace)
                assert window.rows[0]['value']>0>window.rows[1]['value']
                window.low.set(str(window.rows[1]['value']*1.1))
                window.high.set('-1')
                window.apply()
                assert workspace.batch_recipe.screening.integral_abs is False
                assert workspace.batch_recipe.screening.integral_low_ppm==4.8
                workspace.batch_recipe.save(base/f'{workspace.source_mode}_window.json')
                assert Session.load(base/f'{workspace.source_mode}_window.json').screening==workspace.batch_recipe.screening
                workspace.batch_output.set(str(base/f'{workspace.source_mode}_integral.csv'))
                workspace.run_batch()
                settle(workspace)
                assert [r['spectrum_number'] for r in workspace.batch_rows]==['11']
                workspace.open_screening()
                window=workspace.screening_window
                settle(workspace)
                window.calculate()
                settle(workspace)
                # A stale plot cannot be applied to a different folder/recipe.
                workspace.batch_root.set(str(base))
                messages=[]
                workspace.error=messages.append
                window.apply()
                assert messages and not window.closed
                workspace.error=fail
                workspace.batch_root.set(str(dataset))
                window.close()
                # A file-read error stays inside the preview window and switching files recovers.
                workspace.open_screening()
                window=workspace.screening_window
                settle(workspace)
                broken=paths[2]/'1r' if workspace.source_mode=='pdata' else paths[2]
                original=broken.read_bytes()
                try:
                    broken.write_bytes(b'')
                    window.preview_number.set(window.identifiers[2])
                    window.load_preview()
                    settle(workspace)
                    assert not window.closed and 'Ошибка' in window.preview_status.get()
                finally:
                    broken.write_bytes(original)
                window.load_preview()
                settle(workspace)
                assert 'Просмотр без выравнивания' in window.preview_status.get()
                window.close()
                workspace.clear_screening()
                assert not workspace.batch_recipe.screening.enabled
                assert 'Без отбора' in workspace.screening_summary.cget('text')
                workspace.open_screening()
                window=workspace.screening_window
                window.calculate()
                window.close()
                settle(workspace)  # closing while the worker runs must be safe

                express = base/f'express_{workspace.source_mode}'
                _, recipe = series(express, workspace.source_mode, baseline=120.)
                recipe.regions[0].baseline = BaselineSettings(method='interp_pts')
                recipe.batch_phase = BatchPhaseSettings('fixed', True, 60., 90., 'chosen', workspace.source_mode)
                workspace.apply_recipe(recipe)
                workspace.batch_root.set(str(express))
                workspace.open_screening()
                window = workspace.screening_window
                settle(workspace)
                spectrum = window.preview_spectrum
                assert spectrum.phases == (60., 90.)
                assert 'P0=60°' in window.preview_status.get() and 'Локальная база из рецепта' in window.preview_status.get()
                corrected = direct_region(spectrum, recipe.regions[0])
                x, y = window.preview_ax.lines[0].get_data()
                valid = np.isfinite(x)
                target = np.interp(5., corrected.x, corrected.corrected)
                assert np.isclose(np.interp(5., x[valid], y[valid]), target)
                assert not np.isclose(target, np.interp(5., spectrum.ppm, spectrum.intensity))
                window.metric.set('Интеграл выбранной области')
                x, y = window.preview_ax.lines[0].get_data()
                valid = np.isfinite(x)
                magnitude = np.hypot(corrected.corrected,
                                     np.interp(corrected.x, spectrum.ppm, spectrum.complex_spectrum.imag))
                assert np.isclose(np.interp(5., x[valid], y[valid]), np.interp(5., corrected.x, magnitude))
                window.close()
            assert not errors,errors
        print('PASS: raw/pdata screening, optional alignment, unaligned preview recovery, both plot wheel zoom, fixed/normalized display, ppm window drag, signed/abs integration, Y selection and JSON/batch')
    finally:
        if child is not None and not child.closed:child.close()
        if not app.closed:app.close()


if __name__=='__main__':main()
