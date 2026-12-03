"""Interactive metric preview and vertical range selection before a batch."""
import copy
import threading
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import numpy as np
from matplotlib.figure import Figure
from matplotlib.widgets import SpanSelector

from .desktop_display import SpectrumCanvas, fit_window, style_live_figure, display_factor
from .i18n import canonical, tr, translate_widgets
from .navigation import PlotNavigation
from .screening import ScreeningSettings, scan_spectra, screening_traces


METRICS = {'RG приёмника': 'rg', 'Интеграл выбранной области': 'abs_integral',
           'Интенсивность выбранного сигнала': 'signal'}


class ScreeningWindow:
    def __init__(self, app, root, paths, recipe, recursive):
        self.app, self.root_path, self.paths = app, Path(root), paths
        self.recipe, self.recursive = copy.deepcopy(recipe), recursive
        self.context = app.screening_context(include_alignment=False)
        self.rows, self.span, self.scatter, self.area_span = [], None, None, None
        self.closed, self.busy, self.loading = False, False, True
        self.cancel_event = threading.Event()
        self.preview_revision = 0
        self.job_number = 0
        self.window = tk.Toplevel(app.root)
        self.window.title('Отбор спектров перед анализом')
        self.window.protocol('WM_DELETE_WINDOW', self.close)
        fit_window(self.window, width=1450, height=950, min_width=1040, min_height=680)
        self.window.translate_choices = self.translate_choices
        outer = ttk.Frame(self.window, padding=10)
        outer.pack(fill='both', expand=True)
        footer = ttk.Frame(outer)
        footer.pack(side='bottom', fill='x', pady=(6, 0))
        self.apply_button = ttk.Button(footer, text='Применить отбор', command=self.apply)
        self.apply_button.pack(side='right', padx=4)
        ttk.Button(footer, text='Закрыть', command=self.close).pack(side='right', padx=4)
        ttk.Label(footer, text='Колесо: Y; Ctrl+колесо: X; Shift+колесо: сдвиг; двойной щелчок: сброс.',
                  wraplength=750, foreground='#65758a').pack(side='left', padx=4)
        split = ttk.Panedwindow(outer, orient='horizontal')
        split.pack(fill='both', expand=True)
        from .gui import ScrollPanel, SpectrumToolbar
        sidebar = ScrollPanel(split)
        sidebar.configure(width=round(340*display_factor(self.window)))
        split.add(sidebar, weight=0)
        controls = sidebar.body
        controls.columnconfigure(0, weight=1)
        ttk.Label(controls, text='Критерий отбора').pack(anchor='w', pady=(3, 4))
        self.metric = tk.StringVar(self.window)
        self.metric_combo = ttk.Combobox(controls, textvariable=self.metric, state='readonly', width=37)
        self.metric_combo.pack(fill='x', pady=4)
        action = ttk.Frame(controls)
        action.pack(fill='x', pady=5)
        self.calculate_button = ttk.Button(action, text='Рассчитать метрику', command=self.calculate)
        self.calculate_button.pack(side='left', padx=(0, 5))
        self.stop_button = ttk.Button(action, text='Остановить', command=self.cancel_event.set, state='disabled')
        self.stop_button.pack(side='left')
        self.metric_hint = ttk.Label(controls, wraplength=300, foreground='#65758a')
        self.metric_hint.pack(fill='x', pady=5)
        ttk.Separator(controls).pack(fill='x', pady=8)
        ttk.Label(controls, text='Предпросмотр спектра').pack(anchor='w', pady=3)
        self.preview_number = tk.StringVar(self.window)
        self.identifiers = [p.relative_to(self.root_path).as_posix() for p in paths]
        self.preview_combo = ttk.Combobox(controls, textvariable=self.preview_number, values=self.identifiers,
                                        state='readonly', width=37)
        self.preview_combo.pack(fill='x', pady=4)
        self.preview_combo.bind('<<ComboboxSelected>>', lambda _: self.load_preview())
        browse = ttk.Frame(controls)
        browse.pack(fill='x', pady=3)
        ttk.Button(browse, text='←', width=3, command=lambda: self.browse(-1)).pack(side='left')
        ttk.Button(browse, text='→', width=3, command=lambda: self.browse(1)).pack(side='left', padx=4)
        ttk.Button(browse, text='Показать спектр', command=self.load_preview).pack(side='left')
        self.preview_status = tk.StringVar(self.window)
        ttk.Label(controls, textvariable=self.preview_status, wraplength=300).pack(fill='x', pady=3)
        self.ppm = tk.StringVar(self.window, value='' if recipe.screening.signal_ppm is None else f'{recipe.screening.signal_ppm:.9g}')
        ppm_frame = self.signal_frame = ttk.LabelFrame(controls, text='Точка сигнала', padding=6)
        ttk.Label(ppm_frame, text='Частота сигнала, ppm').pack(side='left', padx=4)
        self.ppm_entry = ttk.Entry(ppm_frame, textvariable=self.ppm, width=17)
        self.ppm_entry.pack(side='left', padx=4)
        self.integral_frame = ttk.LabelFrame(controls, text='Область интегрирования, ppm', padding=6)
        self.integral_low = tk.StringVar(self.window, value='' if recipe.screening.integral_low_ppm is None else str(recipe.screening.integral_low_ppm))
        self.integral_high = tk.StringVar(self.window, value='' if recipe.screening.integral_high_ppm is None else str(recipe.screening.integral_high_ppm))
        self.integral_abs = tk.BooleanVar(self.window, value=recipe.screening.integral_abs)
        self.integral_entries = []
        for label, variable in [('От', self.integral_low), ('До', self.integral_high)]:
            row = ttk.Frame(self.integral_frame)
            row.pack(fill='x', pady=3)
            ttk.Label(row, text=label, width=4).pack(side='left')
            entry = ttk.Entry(row, textvariable=variable, width=17)
            entry.pack(side='left', fill='x', expand=True)
            self.integral_entries.append(entry)
        self.abs_check = ttk.Checkbutton(self.integral_frame, text='abs комплексного спектра', variable=self.integral_abs)
        self.abs_check.pack(anchor='w', pady=3)
        ttk.Button(self.integral_frame, text='Весь спектр', command=self.whole_spectrum).pack(anchor='w', pady=3)
        ttk.Label(self.integral_frame, text='Выделите ppm-окно на верхнем графике. Можно перетаскивать его границы.',
                  wraplength=285, foreground='#65758a').pack(fill='x', pady=3)
        self.view_frame = ttk.LabelFrame(controls, text='Масштаб просмотра', padding=6)
        self.view_frame.pack(fill='x', pady=7)
        self.keep_scale = tk.BooleanVar(self.window, value=True)
        self.normalize = tk.BooleanVar(self.window, value=False)
        ttk.Checkbutton(self.view_frame, text='Сохранять масштаб между спектрами', variable=self.keep_scale,
                        command=lambda: self.draw_preview(reset_y=True)).pack(anchor='w')
        ttk.Checkbutton(self.view_frame, text='Нормировать только предпросмотр', variable=self.normalize,
                        command=lambda: self.draw_preview(reset_y=True)).pack(anchor='w', pady=3)
        ttk.Button(self.view_frame, text='Уместить оба графика', command=self.reset).pack(anchor='w', pady=3)
        plot_frame = ttk.Frame(split)
        split.add(plot_frame, weight=1)
        self.figure = Figure(figsize=(10.7, 6), dpi=100, facecolor='white', layout='constrained')
        grid = self.figure.add_gridspec(2, 1, height_ratios=(1, 1.25))
        self.preview_ax = self.figure.add_subplot(grid[0])
        self.metric_ax = self.figure.add_subplot(grid[1])
        self.canvas = SpectrumCanvas(self.figure, master=plot_frame)
        self.toolbar = SpectrumToolbar(self.canvas, plot_frame, pack_toolbar=False)
        self.toolbar.pack(fill='x')
        self.canvas.get_tk_widget().pack(fill='both', expand=True)
        self.navigation = PlotNavigation(self.canvas, (self.preview_ax,), self.preview_limits,
                                         blocked=lambda: bool(self.toolbar.mode))
        self.metric_navigation = PlotNavigation(self.canvas, (self.metric_ax,), self.metric_limits,
                                                blocked=lambda: bool(self.toolbar.mode))
        self.canvas.spectrum_navigation = self
        self.canvas.mpl_connect('button_press_event', self.pick_signal)
        self.preview_spectrum = None
        self.preview_traces = []
        self.preview_warnings = []
        self.marker = None
        self.progress = ttk.Progressbar(controls, mode='determinate')
        self.progress.pack(fill='x', pady=4)
        bounds = ttk.LabelFrame(controls, text='Допустимый диапазон метрики (ось Y)', padding=6)
        bounds.pack(fill='x', pady=5)
        self.low = tk.StringVar(self.window, value='' if recipe.screening.low is None else str(recipe.screening.low))
        self.high = tk.StringVar(self.window, value='' if recipe.screening.high is None else str(recipe.screening.high))
        for label, variable in [('От', self.low), ('До', self.high)]:
            row = ttk.Frame(bounds)
            row.pack(fill='x', pady=3)
            ttk.Label(row, text=label, width=4).pack(side='left')
            ttk.Entry(row, textvariable=variable, width=17).pack(side='left', fill='x', expand=True)
        ttk.Label(bounds, text='Пустая граница — без ограничения.', wraplength=285,
                  foreground='#65758a').pack(fill='x', pady=3)
        self.summary = tk.StringVar(self.window)
        ttk.Label(controls, textvariable=self.summary, wraplength=300).pack(fill='x', pady=5)
        ttk.Label(controls, text='Выделите диапазон по оси Y на нижнем графике. Границы включаются. Метрики будут пересчитаны при запуске серии.',
                  wraplength=300, foreground='#65758a').pack(fill='x', pady=5)
        controls.bind('<Configure>', self.reflow_controls, add='+')
        self.metric.set(next(label for label, code in METRICS.items() if code == recipe.screening.metric))
        self.preview_number.set(self.identifiers[0])
        self.metric.trace_add('write', lambda *_: self.metric_changed())
        self.ppm.trace_add('write', lambda *_: self.signal_changed())
        self.integral_low.trace_add('write', lambda *_: self.integral_changed())
        self.integral_high.trace_add('write', lambda *_: self.integral_changed())
        self.integral_abs.trace_add('write', lambda *_: self.metric_changed(reset=False))
        self.low.trace_add('write', lambda *_: self.paint_selection())
        self.high.trace_add('write', lambda *_: self.paint_selection())
        translate_widgets(self.window, app.language)
        self.loading = False
        self.metric_changed(reset=False)
        self.load_preview()

    def reflow_controls(self, event):
        if event.width < 200:
            return
        width = event.width-32
        stack = list(event.widget.winfo_children())
        while stack:
            widget = stack.pop()
            stack.extend(widget.winfo_children())
            if isinstance(widget, ttk.Label) and float(widget.cget('wraplength') or 0) > 0:
                if float(widget.cget('wraplength')) != width:
                    widget.configure(wraplength=width)

    def translate_choices(self, language):
        loading, self.loading = self.loading, True
        self.metric_combo.configure(values=[tr(label, language) for label in METRICS])
        self.metric.set(tr(canonical(self.metric.get()), language))
        self.loading = loading
        if not loading:
            self.draw_metric()
            if self.preview_spectrum is not None:
                self.preview_ax.set_title(tr('Предпросмотр спектра', language)+': '+self.preview_number.get(), loc='left')
                self.preview_ax.set_xlabel(tr('Химический сдвиг (ppm)', language))
                self.preview_ax.set_ylabel(tr('Относительная интенсивность' if self.normalize.get() else 'Интенсивность', language))
                self.canvas.draw_idle()

    def preview_limits(self):
        if self.preview_spectrum is not None:
            return self.preview_spectrum.ppm[0], self.preview_spectrum.ppm[-1]
        return 0., 10.

    def metric_limits(self):
        positions = getattr(self, 'metric_positions', [0., 1.])
        return min(positions)-.5, max(positions)+.5

    def reset(self, axis=None):
        self.navigation.reset(axis)
        self.metric_navigation.reset(axis)
        self.paint_selection()

    def browse(self, step):
        index = self.identifiers.index(self.preview_number.get())
        index = max(0, min(len(self.paths)-1, index+step))
        self.preview_number.set(self.identifiers[index])
        self.load_preview()

    def rule(self, enabled=False):
        def number(variable):
            text = variable.get().strip().replace(',', '.')
            return float(text) if text else None
        code = METRICS[canonical(self.metric.get())]
        previous = self.recipe.screening
        result = ScreeningSettings(enabled, code, number(self.low), number(self.high),
                                   number(self.ppm) if code == 'signal' else previous.signal_ppm,
                                   number(self.integral_low) if code == 'abs_integral' else previous.integral_low_ppm,
                                   number(self.integral_high) if code == 'abs_integral' else previous.integral_high_ppm,
                                   bool(self.integral_abs.get()))
        result.validate(require_signal=True)
        return result

    def metric_changed(self, reset=True):
        if self.loading:
            return
        if reset:
            self.loading = True
            self.low.set('')
            self.high.set('')
            self.loading = False
        self.rows = []
        code = METRICS[canonical(self.metric.get())]
        signal = code == 'signal'
        self.signal_frame.pack_forget()
        self.integral_frame.pack_forget()
        if signal:
            self.signal_frame.pack(before=self.view_frame, fill='x', pady=6)
        elif code == 'abs_integral':
            self.integral_frame.pack(before=self.view_frame, fill='x', pady=6)
        hints = {
            'rg': 'RG из acqus. Выравнивание при отборе и просмотре отключено.',
            'abs_integral': 'Интеграл после локальной базы из рецепта. Выравнивание — по флажку серии; предпросмотр без выравнивания.',
            'signal': 'Знаковая интенсивность в точке ppm, после локальной базы. Выравнивание при отборе и просмотре отключено.'}
        from .i18n import set_label
        set_label(self.metric_hint, hints[METRICS[canonical(self.metric.get())]])
        self.ppm_entry.configure(state='normal' if signal and not self.busy else 'disabled')
        self.draw_metric()
        self.draw_preview(reset_y=True)

    def signal_changed(self):
        if self.loading:
            return
        if METRICS[canonical(self.metric.get())] == 'signal':
            self.rows = []
            self.draw_metric()
        self.draw_marker()

    def integral_changed(self):
        if self.loading:
            return
        if METRICS[canonical(self.metric.get())] == 'abs_integral':
            self.rows = []
            self.draw_metric()
        self.update_area_span()

    def select_ppm(self, low, high):
        if self.busy or low == high:
            return
        self.loading = True
        self.integral_low.set(f'{min(low, high):.12g}')
        self.integral_high.set(f'{max(low, high):.12g}')
        self.loading = False
        self.integral_changed()

    def whole_spectrum(self):
        self.loading = True
        self.integral_low.set('')
        self.integral_high.set('')
        self.loading = False
        self.integral_changed()

    def update_area_span(self):
        if self.area_span is None or self.preview_spectrum is None:
            return
        try:
            low = float(self.integral_low.get().replace(',', '.')) if self.integral_low.get().strip() else self.preview_spectrum.ppm[0]
            high = float(self.integral_high.get().replace(',', '.')) if self.integral_high.get().strip() else self.preview_spectrum.ppm[-1]
            if np.isfinite([low, high]).all() and low < high:
                self.area_span.extents = (low, high)
        except ValueError:
            pass
        self.canvas.draw_idle()

    def submit(self, name, work, ready, valid=None):
        self.job_number += 1
        def guarded_work():
            try:
                return work(), None
            except Exception as exc:
                return None, str(exc)
        def guarded_ready(result):
            if self.closed or (valid is not None and not valid()):
                return
            value, error = result
            if error:
                if name == 'scan':
                    self.set_busy(False)
                self.preview_status.set(self.app.t('Ошибка: ')+self.app.t(error))
            else:
                ready(value)
        self.app.submit(f'screen_{id(self)}_{name}_{self.job_number}', guarded_work, guarded_ready)

    def load_preview(self):
        if self.closed:
            return
        self.preview_revision += 1
        revision = self.preview_revision
        index = self.identifiers.index(self.preview_number.get())
        def work():
            from .core import load_source
            from .phase_transfer import process_for_batch
            spectrum = process_for_batch(load_source(self.paths[index], self.recipe.processing), self.recipe)
            traces, warnings = screening_traces(spectrum, self.recipe, spectrum.ppm[0], spectrum.ppm[-1],
                                                include_abs=True, preview=True)
            return spectrum, traces, warnings
        def ready(result):
            if revision != self.preview_revision:
                return
            had_previous = self.preview_spectrum is not None
            self.preview_spectrum, self.preview_traces, self.preview_warnings = result
            self.draw_preview(new_source=had_previous)
        self.submit('preview', work, ready, valid=lambda: revision == self.preview_revision)

    def draw_preview(self, new_source=False, reset_y=False):
        if self.preview_spectrum is None:
            return
        if self.area_span is not None:
            self.area_span.disconnect_events()
            self.area_span = None
        self.navigation.before_draw('screening_preview')
        if new_source and self.keep_scale.get():
            self.navigation.overrides[self.preview_ax] = dict(x=self.preview_ax.get_xlim(), y=self.preview_ax.get_ylim())
        elif new_source:
            self.navigation.overrides.clear()
        if reset_y:
            self.navigation.overrides.setdefault(self.preview_ax, {}).pop('y', None)
        spectrum = self.preview_spectrum
        self.preview_ax.clear()
        self.marker = None
        integral_mode = METRICS[canonical(self.metric.get())] == 'abs_integral'
        show_abs = integral_mode and self.integral_abs.get()
        missing_abs = show_abs and any(magnitude is None for _, _, magnitude in self.preview_traces)
        x = np.concatenate([np.r_[points, np.nan] for points, _, _ in self.preview_traces])
        y = np.concatenate([np.r_[magnitude if show_abs and not missing_abs else intensity, np.nan]
                            for _, intensity, magnitude in self.preview_traces])
        peak = float(np.nanmax(np.abs(y))) or 1.
        if self.normalize.get():
            y = y/peak
            peak = 1.
        self.preview_ax.plot(x, y, color='#245a81', lw=.85)
        self.preview_ax.set_xlim(spectrum.ppm[-1], spectrum.ppm[0])
        if self.keep_scale.get() or self.normalize.get():
            bottom = -.05*peak if show_abs and not missing_abs else -1.05*peak
            self.preview_ax.set_ylim(bottom, 1.05*peak)
        self.preview_ax.set_title(self.app.t('Предпросмотр спектра')+': '+self.preview_number.get(), loc='left')
        self.preview_ax.set_xlabel(self.app.t('Химический сдвиг (ppm)'))
        self.preview_ax.set_ylabel(self.app.t('Относительная интенсивность' if self.normalize.get() else 'Интенсивность'))
        self.preview_ax.grid(alpha=.15)
        if integral_mode:
            self.area_span = SpanSelector(self.preview_ax, self.select_ppm, 'horizontal', useblit=True,
                props=dict(facecolor='#4286ba', alpha=.18), interactive=True, drag_from_anywhere=False, button=1)
            self.area_span.set_active(not self.busy)
            self.update_area_span()
        notice = [self.app.t('Просмотр без выравнивания')]
        phase = self.recipe.batch_phase
        if phase.mode == 'fixed':
            notice.append(self.app.t('Фиксированная фаза') + f' P0={phase.p0:g}°, P1={phase.p1:g}°')
        if any(region.baseline.method != 'none' for region in self.recipe.regions):
            notice.append(self.app.t('Локальная база из рецепта'))
        if missing_abs:
            notice.append(self.app.t('Для метрики abs в pdata нужен мнимый канал 1i.'))
        if self.preview_warnings:
            notice.append(self.app.t('Ошибка: ') + self.app.t(self.preview_warnings[0]))
        self.preview_status.set('\n'.join(notice))
        self.navigation.after_draw()
        self.draw_marker()
        style_live_figure(self.figure, self.app.session.appearance.ui_scale_percent)
        self.canvas.draw_idle()

    def pick_signal(self, event):
        if (self.busy or event.dblclick or event.inaxes != self.preview_ax or event.button != 1 or event.xdata is None
                or self.toolbar.mode or METRICS[canonical(self.metric.get())] != 'signal'):
            return
        self.ppm.set(f'{event.xdata:.9g}')

    def draw_marker(self):
        if self.marker is not None:
            self.marker.remove()
            self.marker = None
        try:
            if METRICS[canonical(self.metric.get())] != 'signal':
                return
            value = float(self.ppm.get().replace(',', '.'))
            if np.isfinite(value):
                self.marker = self.preview_ax.axvline(value, color='#b44747', lw=1, ls='--')
        except ValueError:
            pass
        self.canvas.draw_idle()

    def set_busy(self, value):
        self.busy = value
        self.calculate_button.configure(state='disabled' if value else 'normal')
        self.stop_button.configure(state='normal' if value else 'disabled')
        self.metric_combo.configure(state='disabled' if value else 'readonly')
        signal = METRICS[canonical(self.metric.get())] == 'signal'
        self.ppm_entry.configure(state='normal' if signal and not value else 'disabled')
        self.apply_button.configure(state='normal' if self.rows and not value else 'disabled')
        for entry in self.integral_entries:
            entry.configure(state='disabled' if value else 'normal')
        self.abs_check.configure(state='disabled' if value else 'normal')
        if self.span is not None:
            self.span.set_active(not value)
        if self.area_span is not None:
            self.area_span.set_active(not value)

    def calculate(self):
        if self.busy:
            return
        try:
            rule = self.rule()
            if self.context != self.app.screening_context(include_alignment=False):
                raise ValueError('Папка или рецепт изменились. Откройте отбор заново.')
            self.recipe.alignment = copy.deepcopy(self.app.screening_recipe().alignment)
        except ValueError as exc:
            return self.app.error(str(exc))
        self.recipe.screening = rule
        self.rows = []
        self.set_busy(True)
        self.cancel_event.clear()
        self.progress.configure(value=0, maximum=len(self.paths))
        self.summary.set(self.app.t('Предподготовка спектров и расчёт метрики…'))
        def progress(number, total, _row):
            self.app.queue.put(('screen_progress', self, number, total))
        def ready(result):
            rows, stopped = result
            self.rows = [] if stopped else rows
            self.set_busy(False)
            self.draw_metric()
            if stopped:
                self.summary.set(self.app.t('Расчёт метрик остановлен. Повторите расчёт перед применением отбора.'))
        self.submit('scan', lambda: scan_spectra(self.root_path, self.recipe, self.recursive,
                                               progress, self.cancel_event.is_set), ready)

    def draw_metric(self):
        context = (METRICS[canonical(self.metric.get())], tuple((r['spectrum_id'], r['value'], r['error']) for r in self.rows))
        self.metric_navigation.before_draw(context)
        if self.span is not None:
            self.span.disconnect_events()
            self.span = None
        self.metric_ax.clear()
        self.scatter = None
        self.metric_ax.set_xlabel(self.app.t('Номер спектра'))
        self.metric_ax.set_ylabel(self.app.t(canonical(self.metric.get())))
        self.metric_ax.set_title(self.app.t('Выделите допустимый диапазон по оси Y'), loc='left')
        if self.rows:
            numbers = [r['spectrum_number'] for r in self.rows]
            try:
                positions = [float(n) for n in numbers]
                if len(set(positions)) != len(positions) or not np.isfinite(positions).all():
                    raise ValueError
            except ValueError:
                positions = [r['sequence_index'] for r in self.rows]
            valid = [(i, r) for i, r in enumerate(self.rows) if r['value'] is not None and not r['error']]
            self.valid_rows = [r for _, r in valid]
            self.metric_positions = positions
            self.scatter = self.metric_ax.scatter([positions[i] for i, _ in valid], [r['value'] for _, r in valid], s=34)
            self.metric_ax.set_xticks(positions[::max(1, len(positions)//12)], numbers[::max(1, len(positions)//12)])
            self.metric_ax.grid(alpha=.2)
            self.span = SpanSelector(self.metric_ax, self.select_range, 'vertical', useblit=True,
                                     props=dict(facecolor='#57a777', alpha=.16), interactive=True,
                                     drag_from_anywhere=False, button=1)
        else:
            self.summary.set(self.app.t('Выберите критерий и нажмите «Рассчитать метрику».'))
        self.apply_button.configure(state='normal' if self.rows and not self.busy else 'disabled')
        style_live_figure(self.figure, self.app.session.appearance.ui_scale_percent)
        self.metric_navigation.after_draw()
        self.paint_selection()
        self.canvas.draw_idle()

    def select_range(self, low, high):
        if self.busy:
            return
        self.loading = True
        self.low.set(f'{min(low, high):.12g}')
        self.high.set(f'{max(low, high):.12g}')
        self.loading = False
        self.paint_selection()

    def paint_selection(self):
        if self.loading or not self.rows:
            return
        try:
            rule = self.rule()
        except ValueError as exc:
            self.summary.set(self.app.t(str(exc)))
            return
        accepted = [rule.accepts(r['value']) for r in self.valid_rows]
        if self.scatter is not None:
            self.scatter.set_facecolors(['#278258' if keep else '#acb4be' for keep in accepted])
        if self.span is not None:
            low, high = self.metric_ax.get_ylim()
            self.span.extents = (low if rule.low is None else rule.low, high if rule.high is None else rule.high)
        errors = [r for r in self.rows if r['error']]
        text = self.app.t('Выбрано: {selected} из {total}; ошибок метрики: {errors}.').format(
            selected=sum(accepted), total=len(self.rows), errors=len(errors))
        if errors:
            text += '\n'+'; '.join(r['spectrum_id']+': '+self.app.t(r['error']) for r in errors[:3])
        self.summary.set(text)
        self.canvas.draw_idle()

    def apply(self):
        if self.busy or not self.rows:
            return
        try:
            if self.context != self.app.screening_context(include_alignment=False):
                raise ValueError('Папка или рецепт изменились. Откройте отбор заново.')
            rule = self.rule(enabled=True)
            if rule.metric == 'abs_integral' and self.recipe.alignment != self.app.screening_recipe().alignment:
                raise ValueError('Выравнивание изменилось. Пересчитайте метрику.')
            if not any(rule.accepts(r['value']) for r in self.rows if r['value'] is not None and not r['error']):
                raise ValueError('Диапазон не выбирает ни одного спектра.')
            self.app.session.screening = copy.deepcopy(rule)
            if self.app.batch_recipe is None:
                self.app.batch_recipe = copy.deepcopy(self.recipe)
            self.app.batch_recipe.screening = copy.deepcopy(rule)
            self.app.refresh_screening_summary()
            self.close()
        except ValueError as exc:
            self.app.error(str(exc))

    def close(self):
        self.closed = True
        self.cancel_event.set()
        if self.span is not None:
            self.span.disconnect_events()
        if self.area_span is not None:
            self.area_span.disconnect_events()
        self.navigation.disconnect()
        self.metric_navigation.disconnect()
        self.window.destroy()
