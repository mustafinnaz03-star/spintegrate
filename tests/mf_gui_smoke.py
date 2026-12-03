"""Exercise real rectangle drags, refresh, box plot and statistics export in Tk."""
from dataclasses import replace
import json
import sys
import tempfile
import tkinter as tk
from tkinter import ttk
from pathlib import Path

import numpy as np
from matplotlib import rc_context
from matplotlib.backend_bases import MouseEvent

project = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project))

from spintegrate.core import Spectrum, analyze, save_analysis
from spintegrate.gui import SpintegrateApp
from spintegrate.table_io import open_table, table_reader
from fit_library_gui_smoke import wait_until
from test_pdata_direct import direct_recipe


def drag(plot, bounds):
    plot.canvas.draw()
    x1, x2, y1, y2 = bounds
    for name, xy in [('button_press_event', (x1, y1)), ('motion_notify_event', (x2, y2)),
                     ('button_release_event', (x2, y2))]:
        x, y = plot.ax.transData.transform(xy)
        event = MouseEvent(name, plot.canvas, x, y, button=1)
        plot.canvas.callbacks.process(name, event)
    assert plot.editor is not None, bounds
    return plot.editor


def main():
    with tempfile.TemporaryDirectory(prefix='spintegrate_mf_') as directory:
        base = Path(directory)
        inputs = base/'archives'
        inputs.mkdir()
        recipe = direct_recipe()
        recipe.integrals = [replace(recipe.integrals[0], name=name) for name in ('A', 'B', 'C')]
        x = np.linspace(2., 5., 101)
        y = np.ones_like(x)
        spectrum = Spectrum(x, y, y.astype(complex), 400., 1200., 'removed-exp.npz', (0., 0.), [])
        template = analyze(spectrum, recipe)

        def fixture(number, scale):
            values = {'A': scale, 'B': scale*10, 'C': -scale*2}
            save_analysis(inputs/f'{number}.spfit', replace(template, integrals=values), recipe, number=number)

        for number, scale in [(10, 1), (20, 2), (40, 4), ('nonnumeric', 1)]:
            fixture(number, scale)

        root = tk.Tk()
        app = SpintegrateApp(root)
        errors = []
        root.report_callback_exception = lambda _type, exc, _traceback: errors.append(exc)
        app.error = lambda message: errors.append(message)
        try:
            tab = app.visualization_mf_tab
            tab.page_size = 2
            app.tabs.select(tab)
            app.dialog = lambda *_args, **_kwargs: str(inputs)
            tab.open_button.invoke()
            wait_until(root, lambda: tab.scan_job not in app.jobs)
            assert len(tab.rows) == 4 and len(tab.tree.get_children()) == 2
            tab.next_page.invoke()
            assert tab.tree.get_children() == ('2', '3')

            # Add a named formula and choose the calculated and original columns.
            tab.monitor_button.invoke()
            root.update()
            dialog = next(w for w in root.winfo_children() if isinstance(w, tk.Toplevel))
            frame = dialog.winfo_children()[0]
            listbox = next(widget for group in frame.winfo_children() for widget in group.winfo_children()
                           if isinstance(widget, tk.Listbox))
            assert listbox.get(0, 'end') == ('A — A', 'B — B', 'C — C')
            metric = next(w for w in frame.winfo_children() if isinstance(w, ttk.LabelFrame))
            name, formula = (w for w in metric.winfo_children() if isinstance(w, ttk.Entry))
            name.insert(0, 'Сумма')
            formula.insert(0, '=A+B')
            next(w for w in metric.winfo_children() if isinstance(w, ttk.Button)).invoke()
            assert listbox.get('end') == 'D — Сумма'
            listbox.selection_set(0, 'end')
            next(w for w in frame.winfo_children() if isinstance(w, ttk.Button)).invoke()
            wait_until(root, lambda: len(tab.monitors) == 1)
            plot = tab.monitors[0]
            root.update()
            assert plot.series['A'].number.tolist() == [10., 20., 40.]
            assert plot.series['Сумма'].value.tolist() == [11., 22., 44.]
            assert plot.data_info.source.endswith('1.')
            app.dialog = lambda *_args, **_kwargs: ('Порядок регистрации', 'Сигнал, отн. ед.')
            plot.axis_labels.button.invoke()
            assert plot.ax.get_xlabel() == 'Порядок регистрации'
            assert plot.ax.get_ylabel() == 'Сигнал, отн. ед.'

            editor = drag(plot, (9., 41., -8.8, 41.))
            editor.value.insert(0, '70')
            editor.apply()
            assert plot.tree.set('1', 'n') == '11'

            editor = drag(plot, (9., 41., 0., 41.))
            editor.mode.current(1)
            editor.update_mode()
            editor.columns.selection_clear(0, 'end')
            editor.columns.selection_set(1)
            editor.value.insert(0, '30,5')
            editor.apply()
            assert plot.tree.set('2', 'n') == '3'

            editor = drag(plot, (9., 41., -8.8, 10.))
            assert editor.mode.current() == 1 and editor.columns.curselection() == (1,)
            editor.mode.current(2)
            editor.update_mode()
            editor.columns.selection_clear(0, 'end')
            editor.columns.selection_set(0)
            editor.columns.selection_set(2)
            editor.value.insert(0, '70')
            editor.apply()
            assert plot.tree.set('3', 'n') == '6'

            editor = drag(plot, (9., 41., -8.8, 5.))
            editor.mode.current(3)
            editor.update_mode()
            assert str(editor.columns['state']) == 'disabled'
            editor.value.insert(0, '70')
            editor.apply()
            assert plot.regions[4].columns == ('A', 'B', 'C', 'Сумма')
            assert plot.tree.set('4', 'n') == '6'

            fixture(30, 3)
            plot.refresh()
            wait_until(root, lambda: len(plot.series['A'].number) == 4)
            assert plot.series['Сумма'].value.tolist() == [11., 22., 33., 44.]
            assert plot.ax.get_xlabel() == 'Порядок регистрации'
            counts = [int(plot.tree.set(str(i), 'n')) for i in (1, 2, 3, 4)]
            assert counts == [15, 4, 8, 8], (counts, plot.regions)

            path = base/'mf_statistics.csv'
            app.dialog = lambda *_args, **_kwargs: str(path)
            plot.choose_output()
            plot.build_button.invoke()
            wait_until(root, lambda: len(plot.reports) == 1)
            with open_table(path) as stream:
                rows = list(table_reader(stream))
            assert [row['point_filter'] for row in rows] == ['all', 'single', 'group', 'by_column', 'by_column']
            assert [int(row['count']) for row in rows] == [15, 4, 8, 4, 4]
            assert json.loads(rows[0]['integral_columns'])[-1] == 'Сумма'
            box_window, box_canvas = plot.reports[0]
            ax = box_canvas.figure.axes[0]
            assert len(ax.patches) == 5 and len(ax.get_legend().texts) == 5
            assert [legend.get_text() for legend in ax.get_legend().texts][-2:] == ['A — A', 'C — C']
            assert [tick.get_text() for tick in ax.get_xticklabels()] == ['30.5', '70']
            button, = (w for w in box_window.winfo_children()[0].winfo_children() if isinstance(w, ttk.Button))
            app.dialog = lambda *_args, **_kwargs: ('Поток, мл/мин', 'Величина сигнала')
            button.invoke()
            with rc_context({'svg.fonttype': 'none'}):
                for canvas, xlabel, ylabel, name in [(plot.canvas, 'Порядок регистрации', 'Сигнал, отн. ед.', 'points'),
                                                    (box_canvas, 'Поток, мл/мин', 'Величина сигнала', 'boxes')]:
                    image = base/f'{name}.svg'
                    canvas.figure.savefig(image)
                    svg = image.read_text(encoding='utf-8')
                    assert svg.count(xlabel) == 1 and svg.count(ylabel) == 1
                    assert 'Числовое значение области' not in svg
                    assert 'Значение интеграла' not in svg
            app.dialog = lambda *_args, **_kwargs: None
            button.invoke()
            assert ax.get_xlabel() == 'Поток, мл/мин'
            app.dialog = lambda *_args, **_kwargs: ('', 'Величина сигнала')
            button.invoke()
            assert not ax.get_xlabel() and ax.get_ylabel() == 'Величина сигнала'
            assert plot.ax.get_xlabel() == 'Порядок регистрации'
            assert not errors, errors
        finally:
            app.close()
    print('MF named formulas, archive refresh, split boxes, CSV and exported axis labels: OK')


if __name__ == '__main__':
    main()
