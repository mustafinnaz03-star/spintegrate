"""Desktop interaction for monitoring archived integrals by spectrum number."""
from pathlib import Path
import colorsys
import math
import tkinter as tk
from tkinter import filedialog, simpledialog, ttk

from matplotlib.colors import to_hex, to_rgba
from matplotlib.figure import Figure
from matplotlib.patches import Patch, Rectangle
from matplotlib.widgets import RectangleSelector

from .appearance import AREA_COLORS
from .desktop_display import SpectrumCanvas, fit_window, scale_explicit_fonts
from .i18n import TranslatedVar, translate_widgets
from .mf_formulas import MFFormula, column_alias, compile_formula
from .mf_statistics import MFRegion, build_series, integral_kind, region_samples, summarize_regions, write_statistics
from .navigation import PlotNavigation
from .table_io import table_number


METHODS = {'lorentzian': 'Лоренцевские интегралы', 'direct': 'Прямые интегралы'}
MODES = {'all': 'Все точки в прямоугольнике', 'single': 'Только выбранный столбец',
         'group': 'Группа столбцов', 'by_column': 'Отдельный ящик для каждого столбца'}
GROUP_COLORS = ('#71448d', '#007a79', '#b2366c', '#755516', '#1a6599', '#557532')


def palette_color(colors, index):
    if index < len(colors):
        return colors[index]
    return to_hex(colorsys.hsv_to_rgb((index*.61803399) % 1., .65, .72))


def ask_axis_labels(parent, title, app, labels):
    class Dialog(simpledialog.Dialog):
        def body(self, frame):
            self.entries = []
            for row, (name, value) in enumerate(zip(('Ось X', 'Ось Y'), labels)):
                ttk.Label(frame, text=app.t(name)).grid(row=row, column=0, padx=(0, 8), sticky='w')
                entry = ttk.Entry(frame, width=46)
                entry.grid(row=row, column=1, pady=4, sticky='ew')
                entry.insert(0, value)
                self.entries.append(entry)
            return self.entries[0]

        def apply(self):
            self.result = tuple(entry.get().strip() for entry in self.entries)

    return Dialog(parent, title).result


class PlotLabels:
    def __init__(self, parent, app, canvas, ax, defaults):
        self.app, self.canvas, self.ax = app, canvas, ax
        self.parent, self.defaults = parent.winfo_toplevel(), defaults
        self.labels = None
        self.button = ttk.Button(parent, text='Подписи осей…', command=self.edit)
        self.update()

    def edit(self):
        labels = self.app.dialog(ask_axis_labels, title='Подписи осей', app=self.app, parent=self.parent,
                                 labels=(self.ax.get_xlabel(), self.ax.get_ylabel()))
        if labels is not None:
            self.labels = labels
            self.update()
            self.canvas.draw_idle()

    def update(self):
        x, y = self.labels if self.labels is not None else tuple(self.app.t(label) for label in self.defaults)
        self.ax.set_xlabel(x, parse_math=False)
        self.ax.set_ylabel(y, parse_math=False)


class MonitorRectangleSelector(RectangleSelector):
    def update_background(self, event):
        # Saving a vector file temporarily replaces TkAgg with a canvas without blitting.
        if self.canvas.supports_blit:
            super().update_background(event)


def column_list(parent, height):
    frame = ttk.Frame(parent)
    frame.pack(fill='both', expand=True, pady=(4, 8))
    box = tk.Listbox(frame, height=height, selectmode='extended', exportselection=False, activestyle='none')
    scroll = ttk.Scrollbar(frame, orient='vertical', command=box.yview)
    box.configure(yscrollcommand=scroll.set)
    box.pack(side='left', fill='both', expand=True)
    scroll.pack(side='right', fill='y')
    return box


class MonitorSetup:
    def __init__(self, tab, toolbar):
        self.tab, self.toolbar = tab, toolbar
        self.app = tab.app
        self.rows = tuple(tab.rows.values())
        self.folder = tab.folder
        self.columns = {kind: {} for kind in METHODS}
        self.formulas = {kind: [] for kind in METHODS}
        for row in self.rows:
            if row['readable']:
                self.columns[integral_kind(row)].update(dict.fromkeys(row['integrals']))
        self.kinds = [kind for kind in METHODS if self.columns[kind]]
        self.window = tk.Toplevel(self.app.root)
        self.window.title('Столбцы графика MF')
        self.window.transient(self.app.root)
        fit_window(self.window, 590, 590, 440, 460)
        frame = ttk.Frame(self.window, padding=12)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text='Метод').pack(anchor='w')
        self.kind_box = ttk.Combobox(frame, values=[self.app.t(METHODS[k]) for k in self.kinds], state='readonly')
        self.kind_box.pack(fill='x', pady=(3, 10))
        self.kind_box.bind('<<ComboboxSelected>>', self.show_columns)
        self.kind_box.current(0)
        ttk.Label(frame, text='Выберите столбцы интегралов (Ctrl+щелчок для нескольких).',
                  wraplength=390).pack(anchor='w')
        self.column_box = column_list(frame, 9)
        self.show_columns()
        metric = ttk.LabelFrame(frame, text='Новая метрика', padding=8)
        metric.pack(fill='x', pady=(0, 8))
        metric.columnconfigure(1, weight=1)
        self.metric_name = tk.StringVar(self.window)
        self.metric_formula = tk.StringVar(self.window)
        for row, (label, variable) in enumerate([('Имя метрики', self.metric_name), ('Формула', self.metric_formula)]):
            ttk.Label(metric, text=label).grid(row=row, column=0, sticky='w', padx=(0, 8), pady=3)
            ttk.Entry(metric, textvariable=variable).grid(row=row, column=1, sticky='ew', pady=3)
        ttk.Button(metric, text='Добавить метрику', command=self.add_formula).grid(row=0, column=2, rowspan=2, padx=(8, 0))
        self.metric_notice = TranslatedVar(self.window, 'Пример формулы: =(A/B)*100')
        ttk.Label(metric, textvariable=self.metric_notice, wraplength=460).grid(row=2, column=0, columnspan=3,
                                                                               sticky='w', pady=(4, 0))
        ttk.Button(frame, text='Открыть график MF', command=self.open_plot,
                   style='Accent.TButton').pack(anchor='e')
        scale_explicit_fonts(self.window, self.app.session.appearance.ui_scale_percent)
        translate_widgets(self.window, self.app.language)
        self.window.grab_set()

    def show_columns(self, _=None, *, select=None):
        kind = self.kinds[self.kind_box.current()]
        self.names = [*self.columns[kind], *(formula.name for formula in self.formulas[kind])]
        self.column_box.delete(0, 'end')
        self.column_box.insert('end', *(f'{column_alias(i)} — {name}' for i, name in enumerate(self.names)))
        if select is None:
            self.column_box.selection_set(0)
        else:
            for i, name in enumerate(self.names):
                if name in select:
                    self.column_box.selection_set(i)
            self.column_box.see('end')
        if hasattr(self, 'metric_notice'):
            self.metric_notice.set('Пример формулы: =(A/B)*100')

    def add_formula(self):
        name, expression = self.metric_name.get().strip(), self.metric_formula.get().strip()
        if not name:
            return self.metric_notice.set('Введите имя метрики.')
        if name in self.names:
            return self.metric_notice.set('Имя метрики уже используется.')
        try:
            compile_formula(expression, (column_alias(i) for i in range(len(self.names))))
        except ValueError as exc:
            return self.metric_notice.set(str(exc))
        kind = self.kinds[self.kind_box.current()]
        selected = {self.names[i] for i in self.column_box.curselection()}
        self.formulas[kind].append(MFFormula(name, expression))
        self.show_columns(select=selected | {name})
        self.metric_name.set('')
        self.metric_formula.set('')

    def open_plot(self):
        names = tuple(self.names[i] for i in self.column_box.curselection())
        if not names:
            return self.app.error('Выберите хотя бы один столбец интегралов.')
        kind = self.kinds[self.kind_box.current()]
        self.tab.open_monitor(self.rows, self.folder, kind, names, tuple(self.columns[kind]),
                              tuple(self.formulas[kind]), self.toolbar)
        self.window.destroy()


class MonitorWindow:
    def __init__(self, tab, folder, kind, series, nonnumeric, source_columns, formulas, toolbar):
        self.tab, self.app = tab, tab.app
        self.folder, self.kind, self.columns = folder, kind, tuple(series)
        self.source_columns, self.formulas = source_columns, formulas
        names = (*source_columns, *(formula.name for formula in formulas))
        self.column_labels = {name: f'{column_alias(i)} — {name}' for i, name in enumerate(names)}
        self.toolbar_type = toolbar
        self.series = series
        self.regions = {}
        self.artists = {}
        self.next_id = 1
        self.mode, self.rule_columns = 'all', self.columns
        self.series_colors = {name: palette_color(AREA_COLORS, i) for i, name in enumerate(self.columns)}
        self.group_colors = {}
        self.editor = None
        self.reports = []
        self.closed = False
        self.window = tk.Toplevel(self.app.root)
        self.window.title('Визуализация_MF')
        self.window.protocol('WM_DELETE_WINDOW', self.close)
        fit_window(self.window, 1450, 890, 960, 620)
        self.path = tk.StringVar(self.window)
        self.notice = TranslatedVar(self.window)
        self.data_info = TranslatedVar(self.window)
        controls = ttk.Frame(self.window, padding=(10, 8))
        controls.pack(fill='x')
        ttk.Button(controls, text='Обновить данные .spfit', command=self.refresh).pack(side='left')
        ttk.Label(controls, textvariable=self.data_info, padding=(10, 0)).pack(side='left')

        footer = ttk.Frame(self.window, padding=(10, 8))
        footer.pack(side='bottom', fill='x')
        footer.columnconfigure(1, weight=1)
        ttk.Label(footer, text='CSV статистики').grid(row=0, column=0, sticky='w')
        ttk.Entry(footer, textvariable=self.path, state='readonly').grid(row=0, column=1, sticky='ew', padx=8)
        ttk.Button(footer, text='Выбрать…', command=self.choose_output).grid(row=0, column=2, padx=(0, 8))
        self.build_button = ttk.Button(footer, text='Построить ящики и сохранить CSV',
                                       command=self.build_report, style='Accent.TButton')
        self.build_button.grid(row=0, column=3)
        ttk.Label(footer, textvariable=self.notice, wraplength=1100).grid(row=1, column=0, columnspan=4,
                                                                           sticky='w', pady=(6, 0))

        panels = ttk.Panedwindow(self.window, orient='horizontal')
        panels.pack(fill='both', expand=True, padx=10)
        plot, saved = ttk.Frame(panels), ttk.Frame(panels, padding=(10, 0))
        panels.add(plot, weight=4)
        panels.add(saved, weight=1)
        ttk.Label(saved, text='Выбранные прямоугольники').pack(anchor='w', pady=(0, 6))
        table = ttk.Frame(saved)
        table.pack(fill='both', expand=True)
        self.tree = ttk.Treeview(table, columns=('value', 'columns', 'n'), show='headings',
                                 selectmode='browse', height=9)
        for key, label, width in [('value', 'Значение', 80), ('columns', 'Столбцы', 180), ('n', 'Точек', 65)]:
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=50, stretch=key == 'columns')
        scrollbar = ttk.Scrollbar(table, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        self.tree.bind('<<TreeviewSelect>>', self.highlight)
        ttk.Button(saved, text='Удалить прямоугольник', command=self.remove_region).pack(anchor='w', pady=7)
        self.rule_summary = TranslatedVar(self.window)
        ttk.Label(saved, textvariable=self.rule_summary, wraplength=310).pack(anchor='w')

        self.figure = Figure(figsize=(8, 5), dpi=100, facecolor='white', layout='constrained')
        self.ax = self.figure.add_subplot()
        self.canvas = SpectrumCanvas(self.figure, master=plot)
        self.axis_labels = PlotLabels(controls, self.app, self.canvas, self.ax, ('Номер спектра', 'Значение интеграла'))
        self.axis_labels.button.pack(side='right')
        self.toolbar = toolbar(self.canvas, plot)
        self.canvas.get_tk_widget().pack(fill='both', expand=True)
        self.toolbar.update()
        self.bounds = (0., 1.)
        self.navigation = PlotNavigation(self.canvas, (self.ax,), lambda: self.bounds,
                                         blocked=lambda: bool(self.toolbar.mode))
        self.selector = MonitorRectangleSelector(self.ax, self.rectangle_selected, button=[1],
                                                 minspanx=4, minspany=4, spancoords='pixels', useblit=True,
                                                 props={'facecolor': '#2774ae', 'edgecolor': '#1e557e', 'alpha': .24})
        self.set_data(series, nonnumeric)
        self.update_rule_summary()
        self.notice.set('Перетащите мышь по графику, чтобы выделить прямоугольник.')
        scale_explicit_fonts(self.window, self.app.session.appearance.ui_scale_percent)
        translate_widgets(self.window, self.app.language)

    def update_rule_summary(self):
        rule = self.app.t(MODES[self.mode])
        if self.mode in ('single', 'group'):
            rule += ' · ' + ', '.join(self.rule_columns)
        self.rule_summary.set(f'Следующий отбор: {rule}')

    def refresh_language(self):
        self.notice.refresh()
        self.data_info.refresh()
        self.update_rule_summary()
        self.axis_labels.update()
        self.canvas.draw_idle()

    def set_data(self, series, nonnumeric):
        self.series = series
        self.navigation.before_draw(self.folder)
        # Keep the selector's artists attached to the same Axes when refreshing data.
        for line in list(self.ax.lines):
            line.remove()
        for patch, label in self.artists.values():
            patch.remove()
            label.remove()
        self.artists.clear()
        if self.ax.get_legend() is not None:
            self.ax.get_legend().remove()
        for name, points in series.items():
            self.ax.plot(points.number, points.value, linestyle='none', marker='o', markersize=3.8,
                         markeredgewidth=0, alpha=.76, color=self.series_colors[name], label=self.column_labels[name])
        populated = [points for points in series.values() if len(points.number)]
        self.ax.set_autoscale_on(True)
        self.ax.relim(visible_only=True)
        self.ax.autoscale_view()
        self.bounds = tuple(sorted(self.ax.get_xlim()))
        self.ax.set_autoscale_on(False)
        self.ax.grid(alpha=.16)
        self.axis_labels.update()
        if populated:
            self.ax.legend(loc='upper right', fontsize=8, ncol=min(3, math.ceil(len(series)/10)))
        self.navigation.after_draw()
        for region in self.regions.values():
            self.draw_region(region)
            self.tree.set(str(region.number), 'n', len(region_samples(series, region)))
        self.highlight()
        count = sum(len(points.value) for points in populated)
        self.data_info.set(f'Точек на графике: {count}. Архивов без числового номера: {nonnumeric}.')
        self.canvas.draw_idle()

    def refresh(self):
        self.notice.set('Обновление данных .spfit…')
        if self.tab.folder == self.folder:
            self.tab.refresh()
        else:
            self.tab.load_folder(self.folder)

    def color_for(self, columns):
        if len(columns) == 1:
            return self.series_colors[columns[0]]
        if columns not in self.group_colors:
            self.group_colors[columns] = palette_color(GROUP_COLORS, len(self.group_colors))
        return self.group_colors[columns]

    def rectangle_selected(self, _press, _release):
        if self.closed or self.toolbar.mode or self.editor is not None:
            return
        bounds = tuple(self.selector.extents)
        if bounds[0] >= bounds[1] or bounds[2] >= bounds[3]:
            return
        self.selector.set_visible(False)
        self.canvas.draw_idle()
        self.editor = RegionDialog(self, bounds)

    def add_region(self, bounds, value, mode, columns):
        region = MFRegion(self.next_id, value, bounds, mode, columns)
        count = len(region_samples(self.series, region))
        if not count:
            raise ValueError('В прямоугольнике нет точек выбранных столбцов.')
        self.regions[region.number] = region
        self.next_id += 1
        self.mode, self.rule_columns = mode, columns
        self.update_rule_summary()
        self.draw_region(region)
        item = str(region.number)
        self.tree.insert('', 'end', iid=item, values=(f'{value:g}', ', '.join(columns), count))
        self.tree.selection_set(item)
        self.tree.see(item)
        self.highlight()

    def draw_region(self, region):
        xlow, xhigh, ylow, yhigh = region.bounds
        color = self.color_for(region.columns)
        patch = Rectangle((xlow, ylow), xhigh-xlow, yhigh-ylow, facecolor=to_rgba(color, .12),
                          edgecolor=color, linewidth=1.2, zorder=1.5)
        self.ax.add_patch(patch)
        label = self.ax.annotate(f'{region.value:g}', (xlow, yhigh), xytext=(5, -5), textcoords='offset points',
                                 color=color, va='top', weight='bold', fontsize=9, annotation_clip=True,
                                 clip_on=True, zorder=4, bbox={'facecolor': 'white', 'alpha': .8, 'edgecolor': 'none'})
        self.artists[region.number] = (patch, label)

    def highlight(self, _event=None):
        selected = self.tree.selection()
        chosen = int(selected[0]) if selected else None
        for number, (patch, _label) in self.artists.items():
            color = self.color_for(self.regions[number].columns)
            patch.set_facecolor(to_rgba(color, .23 if number == chosen else .12))
            patch.set_linewidth(1.9 if number == chosen else 1.2)
        self.canvas.draw_idle()

    def remove_region(self):
        selected = self.tree.selection()
        if selected:
            number = int(selected[0])
            for artist in self.artists.pop(number):
                artist.remove()
            del self.regions[number]
            self.tree.delete(selected[0])
            self.canvas.draw_idle()

    def choose_output(self):
        chosen = self.app.dialog(filedialog.asksaveasfilename, parent=self.window, initialdir=str(self.folder),
                                 title='CSV статистики', initialfile='mf_statistics.csv', defaultextension='.csv',
                                 filetypes=[('CSV', '*.csv')])
        if chosen:
            self.path.set(chosen)

    def build_report(self):
        if not self.regions:
            return self.notice.set('Выделите хотя бы один прямоугольник.')
        if not self.path.get():
            return self.notice.set('Сначала выберите путь для CSV статистики.')
        path = Path(self.path.get())
        if path.suffix.lower() != '.csv' or not path.parent.is_dir():
            return self.notice.set('Выберите путь .csv в существующей папке.')
        regions, series = tuple(self.regions.values()), self.series
        job = f'mf_report_{id(self)}'
        if job in self.app.jobs:
            return
        self.build_button.configure(state='disabled')
        self.notice.set('Расчёт статистики…')

        def work():
            try:
                reports = summarize_regions(series, regions)
                if not any(stats['count'] for _, stats in reports):
                    raise ValueError('В выделенных прямоугольниках нет точек.')
                write_statistics(path, self.folder, self.kind, reports)
                return reports, None
            except (OSError, ValueError) as exc:
                return None, str(exc)

        def ready(result):
            if self.closed:
                return
            self.build_button.configure(state='normal')
            reports, error = result
            if error is not None:
                self.notice.set(f'Ошибка: {error}')
                return
            self.notice.set(f'Статистика сохранена: {path}')
            self.show_boxplot(reports, path)

        self.app.submit(job, work, ready)

    def show_boxplot(self, reports, path):
        window = tk.Toplevel(self.window)
        window.title(self.app.t('Ящики с усами'))
        fit_window(window, 1100, 720, 760, 540)
        figure = Figure(figsize=(9, 6), dpi=100, facecolor='white', layout='constrained')
        ax = figure.add_subplot()
        groups = {}
        for region, stats in sorted(reports, key=lambda item: (item[0].value, item[0].number)):
            if stats['count']:
                groups.setdefault(region.value, []).append((region, stats))
        legend = {}
        for tick, boxes in enumerate(groups.values()):
            width = .76 / len(boxes)
            for index, (region, stats) in enumerate(boxes):
                position = tick + (index-(len(boxes)-1)/2)*width
                color = self.color_for(region.columns)
                bxp = dict(mean=stats['mean'], med=stats['median'], q1=stats['q1'], q3=stats['q3'],
                           whislo=stats['whisker_low'], whishi=stats['whisker_high'], fliers=stats['outlier_values'])
                ax.bxp([bxp], positions=[position], widths=[width*.84], manage_ticks=False, patch_artist=True,
                       showmeans=True, boxprops={'facecolor': to_rgba(color, .3), 'edgecolor': color},
                       whiskerprops={'color': color}, capprops={'color': color},
                       medianprops={'color': '#24354a', 'linewidth': 1.5},
                       meanprops={'marker': 'D', 'markerfacecolor': color, 'markeredgecolor': 'white'},
                       flierprops={'marker': 'o', 'markerfacecolor': 'none', 'markeredgecolor': color, 'markersize': 4})
                label = ', '.join(self.column_labels[name] for name in region.columns)
                legend.setdefault(region.columns, Patch(facecolor=to_rgba(color, .3), edgecolor=color, label=label))
        ax.set_xticks(range(len(groups)), [f'{value:g}' for value in groups], rotation=35 if len(groups)>10 else 0)
        ax.grid(axis='y', alpha=.16)
        ax.set_axisbelow(True)
        ax.legend(handles=list(legend.values()), loc='best', fontsize=8)
        controls = ttk.Frame(window, padding=(10, 6))
        controls.pack(fill='x')
        canvas = SpectrumCanvas(figure, master=window)
        labels = PlotLabels(controls, self.app, canvas, ax, ('Числовое значение области', 'Значение интеграла'))
        labels.button.pack(side='right')
        ttk.Label(controls, text=str(path)).pack(side='left', fill='x', expand=True)
        translate_widgets(controls, self.app.language)
        toolbar = self.toolbar_type(canvas, window)
        canvas.get_tk_widget().pack(fill='both', expand=True)
        toolbar.update()
        canvas.draw_idle()
        self.reports = [(w, c) for w, c in self.reports if w.winfo_exists()]
        self.reports.append((window, canvas))

    def close(self):
        self.closed = True
        self.navigation.disconnect()
        self.selector.disconnect_events()
        self.window.destroy()


class RegionDialog:
    def __init__(self, monitor, bounds):
        self.monitor, self.app, self.bounds = monitor, monitor.app, bounds
        self.window = tk.Toplevel(monitor.window)
        self.window.title('Точки для статистики')
        self.window.transient(monitor.window)
        self.window.protocol('WM_DELETE_WINDOW', self.close)
        fit_window(self.window, 480, 450, 390, 420)
        frame = ttk.Frame(self.window, padding=12)
        frame.pack(fill='both', expand=True)
        self.mode = ttk.Combobox(frame, values=[self.app.t(label) for label in MODES.values()], state='readonly')
        self.mode.pack(fill='x')
        self.mode.current(list(MODES).index(monitor.mode))
        self.mode.bind('<<ComboboxSelected>>', self.update_mode)
        self.columns = column_list(frame, 7)
        self.columns.insert('end', *(monitor.column_labels[name] for name in monitor.columns))
        for i, name in enumerate(monitor.columns):
            if name in monitor.rule_columns:
                self.columns.selection_set(i)
        self.update_mode()
        ttk.Label(frame, text='Числовое значение области').pack(anchor='w')
        self.value = ttk.Entry(frame)
        self.value.pack(fill='x', pady=(3, 6))
        self.error = TranslatedVar(self.window)
        ttk.Label(frame, textvariable=self.error, wraplength=380).pack(fill='x')
        buttons = ttk.Frame(frame)
        buttons.pack(fill='x', pady=(6, 0))
        ttk.Button(buttons, text='Добавить область', command=self.apply, style='Accent.TButton').pack(side='left')
        ttk.Button(buttons, text='Отмена', command=self.close).pack(side='right')
        self.window.bind('<Return>', lambda _: self.apply())
        self.window.bind('<Escape>', lambda _: self.close())
        self.value.focus_set()
        translate_widgets(self.window, self.app.language)
        self.window.grab_set()

    def update_mode(self, _event=None):
        mode = list(MODES)[self.mode.current()]
        self.columns.configure(state='normal')
        if mode in ('all', 'by_column'):
            self.columns.configure(state='disabled')
        elif mode == 'single':
            selected = self.columns.curselection()
            self.columns.configure(selectmode='browse')
            self.columns.selection_clear(0, 'end')
            self.columns.selection_set(selected[0] if selected else 0)
        else:
            self.columns.configure(selectmode='extended')

    def apply(self):
        try:
            value = table_number(self.value.get())
        except ValueError:
            return self.error.set('Введите числовое значение области.')
        mode = list(MODES)[self.mode.current()]
        columns = (self.monitor.columns if mode in ('all', 'by_column')
                   else tuple(self.monitor.columns[i] for i in self.columns.curselection()))
        try:
            self.monitor.add_region(self.bounds, value, mode, columns)
        except ValueError as exc:
            return self.error.set(str(exc))
        self.close()

    def close(self):
        self.monitor.editor = None
        self.window.destroy()
