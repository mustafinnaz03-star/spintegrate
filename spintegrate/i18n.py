"""UI translations. Region names, file paths and numeric settings remain user data."""
import re
import string
import tkinter as tk
from tkinter import ttk


EN = {
    'Фаза серии': 'Batch phase', 'Независимо в каждом спектре': 'Independently for each spectrum',
    'Постоянная с выбранного спектра': 'Fixed from the selected spectrum',
    'Взять текущую фазу': 'Capture current phase', 'Зафиксировать фазу → серия': 'Freeze phase for batch',
    'Фаза определяется заново в каждом спектре; ручные поправки повторяются.':
        'Phase is resolved separately for each spectrum; manual offsets are repeated.',
    'Сначала нажмите «Взять текущую фазу» или «Запомнить → серия» с открытым спектром.':
        'Capture current phase, or click Use for batch with a spectrum open.',
    'Фаза серии ещё не зафиксирована.': 'Batch phase has not been captured yet.',
    'Сначала зафиксируйте фазу выбранного спектра для серии.': 'Capture the selected spectrum’s phase for the batch first.',
    'Фиксирую фазу выбранного спектра для всей серии…': 'Capturing the selected spectrum’s phase for the batch…',
    'Дождитесь фиксации фазы выбранного спектра.': 'Wait for the selected spectrum’s phase to be captured.',
    'Дождитесь окончания серии перед заменой фиксированной фазы.': 'Wait for the batch to finish before replacing its fixed phase.',
    'Дождитесь загрузки спектра с текущими настройками перед фиксацией фазы.':
        'Wait until the spectrum is loaded with the current settings before capturing phase.',
    'В режиме abs фаза не определяется. Выберите фазировку перед фиксацией для серии.':
        'abs mode has no phase to capture. Select a phasing mode first.',
    'Фиксированная фаза серии несовместима с abs. Выберите независимую обработку фазы.':
        'Fixed batch phase cannot be combined with abs. Select independent phase processing.',
    'Источник фиксированной фазы должен совпадать с режимом raw/pdata серии.':
        'The fixed phase source must match the batch raw/pdata mode.',
    'Некорректный режим фазировки серии.': 'Invalid batch phase mode.',
    'Фаза серии P0/P1 должна содержать конечные числа.': 'Batch P0/P1 must be finite numbers.',
    'Некорректный источник фиксированной фазы.': 'Invalid fixed phase source.',
    'Масштаб UI': 'UI scale', 'Скрыть настройки': 'Hide settings', 'Показать настройки': 'Show settings',
    'Развернуть окно': 'Maximize / restore',
    'Масштаб интерфейса: 80, 90, 100, 110, 125 или 150%.': 'UI scale: 80, 90, 100, 110, 125 or 150%.',
    'Лоренцы: ручной выбор пиков': 'Lorentzian fit: manual peaks',
    'Допуск центра ±, ppm': 'Center tolerance ±, ppm',
    'Для ручных пиков: допустимое остаточное смещение после выравнивания.':
        'Manual peaks: allowed residual center shift after alignment.',
    'Размечать пики': 'Mark peaks', 'Отменить пик': 'Undo peak edit', 'Очистить пики': 'Clear peaks',
    'Включите «Размечать пики» для кликов; выключите для выбора областей мышью.':
        'Enable Mark peaks for clicks; disable it to select region bounds by dragging.',
    'Начальные ppm:': 'Initial ppm:', 'Применить пики': 'Apply peaks',
    'Сначала выберите область обработки.': 'Select a processing region first.',
    'Ручные пики: левая кнопка добавляет, правая удаляет ближайший. Ctrl+Z — отмена; Esc — закончить.':
        'Manual peaks: left-click adds; right-click removes nearby. Ctrl+Z: undo; Esc: finish.',
    'Отметьте пик внутри выбранной области обработки.': 'Mark a peak inside the selected processing region.',
    'Для отмены выберите область последнего изменённого пика.': 'Select the last edited peak’s region to undo.',
    'Введите ppm через точку с запятой; десятичный разделитель — точка.': 'Separate ppm values with semicolons; use a decimal point.',
    'Отметьте пики в каждой области. Центры, амплитуды и ширины оптимизируются. Выравнивание серии можно отключить. Интеграл = Σ A × HWHM по итоговым центрам.':
        'Mark peaks in each region. Centers, amplitudes and widths are optimized. Batch alignment is optional. Integral = Σ A × HWHM using fitted centers.',
    'Ручная разметка (старт)': 'Manual marks (initial)', 'Оптимизированные центры': 'Optimized centers',
    'Центр ручного пика достиг границы допуска; проверьте разметку и выравнивание.':
        'A manual peak center reached its bound; inspect the marks and alignment.',
    'Начальная высота ручного пика неположительна; проверьте фазу, базовую линию или разрешите отрицательные амплитуды.':
        'A manual peak starts at a nonpositive height; inspect phase/baseline or allow negative amplitudes.',
    'Допуск смещения ручных пиков должен быть положительным, в ppm.': 'Manual center tolerance must be positive, in ppm.',
    ' №     ppm (оптим.)  A            HWHM ppm     A×HWHM': ' #     ppm (fitted)  A            HWHM ppm     A×HWHM',
    ' №       ppm (оптим.)      A            HWHM ppm        A×HWHM': ' #       ppm (fitted)      A            HWHM ppm        A×HWHM',
    'Колесо мыши:': 'Mouse wheel:', 'Интенсивность': 'Intensity', 'Масштаб ppm': 'ppm zoom',
    'Фаза P0': 'Phase P0', 'Фаза P1': 'Phase P1', 'Сбросить вид': 'Reset view',
    'Опора фазы…': 'Set phase pivot…', 'Ручная поправка P0, °': 'Manual P0 offset, °',
    'Ручная поправка P1, °': 'Manual P1 offset, °', 'Сбросить ручную фазу': 'Reset manual phase',
    'Поправки добавляются к выбранной фазе до LB; колесо не запускает новую автофазировку.':
        'Offsets are added to the selected phase before LB; the wheel does not rerun automatic phasing.',
    'Ручная фазировка недоступна в режиме abs.': 'Manual phasing is unavailable in abs mode.',
    'Для ручной фазировки pdata нужен файл 1i.': 'Manual pdata phasing requires the 1i file.',
    'Щёлкните по спектру, чтобы выбрать опору фазы P1.': 'Click the spectrum to set the P1 phase pivot.',
    'Ctrl+колесо: ppm; Shift+колесо: сдвиг; двойной щелчок: сброс.':
        'Ctrl+wheel: ppm zoom; Shift+wheel: pan; double-click: reset view.',
    'Выравнивание спектров': 'Spectrum alignment', 'Единый сдвиг спектра': 'Whole spectrum',
    'По областям обработки': 'Each processing region', 'Макс. дрейф, ppm': 'Max. drift, ppm',
    'Мин. корреляция': 'Min. correlation', 'Окно: от': 'Window: from', 'до': 'to',
    'Выравнивание, ppm': 'Alignment, ppm',
    'Корреляция': 'Correlation',
    'Подробности рецепта': 'Recipe details',
    'Нажмите «Запомнить → серия» или загрузите JSON настроек.': 'Click Use for batch or load a JSON recipe.',
    'Исходная привязка ppm: метаданные каждого файла.': 'Initial ppm referencing: each file’s metadata.',
    'Опора — первый спектр списка. Пустое окно — весь спектр; для локального режима используются области обработки.':
        'Reference: first spectrum in the list. Blank window uses the full spectrum; regional mode uses processing regions.',
    'Выравнивание: выключено.': 'Spectrum alignment: off.',
    'Исходный контекст': 'Original context', 'Выровненные области': 'Aligned regions',
    'Двигать границы на графике': 'Edit saved regions on plot',
    'Отменить границы': 'Undo region bounds',
    'Выделение мышью заполняет границы новой области.': 'Drag to select bounds for a new region.',
    'Выберите сохранённую область в таблице. Потяните край для изменения размера или середину для перемещения. Ctrl+Z отменяет изменение; Esc отменяет перетаскивание.':
        'Select a saved region in the table. Drag an edge to resize or the middle to move. Ctrl+Z undoes an edit; Esc cancels a drag.',
    'Семейство алгоритмов': 'Algorithm family', 'Поиск метода': 'Find method',
    'Все методы': 'All methods', 'Уиттекер / штрафные наименьшие квадраты': 'Whittaker / penalized least squares',
    'Морфологические': 'Morphological', 'Полиномиальные': 'Polynomial', 'Сплайны': 'Splines',
    'Сглаживание / отсечение пиков': 'Smoothing / peak clipping',
    'Классификация базы и пиков': 'Baseline / peak classification',
    'Оптимизаторы': 'Optimizers', 'Другие методы': 'Other methods',
    'Параметры по умолчанию': 'Reset parameters', 'Справка по методу': 'Method reference',
    'Расширенные параметры': 'Advanced parameters',
    'Опорные позиции, ppm': 'Anchor positions, ppm', 'Отменить изменение базы': 'Undo baseline change',
    'Выбирать опорные точки: левая кнопка добавляет, правая удаляет':
        'Pick baseline anchors: left click adds, right click removes',
    'auto — выбор библиотеки. Списки и объекты вводятся в JSON. Пороговые интенсивности задаются для сигнала, нормированного к max|I| = 1.':
        'auto uses the library default. Enter lists and objects as JSON. Intensity thresholds use a signal normalized to max|I| = 1.',
    'Spintegrate — анализ спектров ЯМР (raw)': 'Spintegrate — raw NMR analysis',
    'Spintegrate — анализ из pdata': 'Spintegrate — processed pdata analysis',
    'Анализировать pdata…': 'Analyze pdata…', 'Анализировать raw…': 'Analyze raw…',
    'Открыть pdata…': 'Open pdata…', 'Номер pdata (procno)': 'pdata processing number',
    'Метод анализа': 'Analysis method', 'Деконволюция Лоренцами': 'Lorentzian deconvolution',
    'Весь спектр + область + интеграл': 'Full spectrum + region + integral', 'Область + интеграл': 'Region + integral',
    'Неизвестный метод анализа: lorentzian или direct.': 'Analysis method must be lorentzian or direct.',
    'Источник спектра должен быть raw или pdata.': 'Spectrum source must be raw or pdata.',
    'Прямое интегрирование областей': 'Direct region integration',
    'Прямое интегрирование': 'Direct integration',
    'Накопленный интеграл по областям': 'Cumulative region integrals',
    'Интеграл (инт. × ppm)': 'Integral (intensity × ppm)',
    'По умолчанию используются 1r и ppm-шкала TopSpin. Фазы PHC0/PHC1 повторно не применяются. Выбранные здесь фаза, LB и zero filling — дополнительная обработка; для неё нужен канал 1i.':
        'By default, TopSpin 1r and its ppm scale are used. PHC0/PHC1 are not applied again. Phase, LB and zero filling here are additional processing and require 1i.',
    'Прямой интеграл = ∫ I(ppm) dppm после локальной коррекции базовой линии. Поиск пиков и подгонка не выполняются. Отрицательные сигналы дают отрицательный вклад.':
        'Direct integral = ∫ I(ppm) dppm after local baseline correction. No peak picking or optimization is used. Negative signals contribute negative area.',
    'Папка pdata с 1r и procs или папка эксперимента': 'pdata folder with 1r and procs, or experiment folder',
    'Загрузка pdata…': 'Loading processed pdata…', 'Интегрирование областей…': 'Integrating regions…',
    'Создана синтетическая серия из четырёх pdata.': 'Created four synthetic pdata spectra.',
    'Сохранить интегралы CSV…': 'Export integrals CSV…',
    'Единицы: интенсивность × ppm; численный интеграл по точным границам.':
        'Units: intensity × ppm; numerical integration with exact bounds.',
    'Прямое интегрирование: поиск пиков и оптимизация не используются.': 'Direct integration: no peak picking or optimization.',
    'Для дополнительной аподизации, фазировки, abs или zero filling pdata нужен файл 1i. Без 1i доступны исходная фазировка TopSpin, базовая линия и анализ областей.':
        'Additional pdata apodization, phase correction, abs or zero filling requires 1i. Without it, imported TopSpin phasing, local baseline correction and region analysis remain available.',
    'Дополнительная обработка применена к спектру после TopSpin; исходная фазировка не повторяется.':
        'Additional processing was applied after TopSpin; imported phase correction was not repeated.',
    'Номер обработки pdata должен быть положительным целым числом.': 'pdata processing number must be a positive integer.',
    'Для pdata выберите файл 1r или папку с 1r и procs.': 'For pdata, select 1r or a folder containing 1r and procs.',
    'Поддерживаются только одномерные обработанные спектры pdata.': 'Only one-dimensional processed pdata spectra are supported.',
    'В procs нужны корректные SF, SW_p, OFFSET и SI для шкалы TopSpin.': 'Valid SF, SW_p, OFFSET and SI in procs are required for the TopSpin axis.',
    'Некорректная шкала TopSpin: SF, SW_p, OFFSET или SI.': 'Invalid TopSpin axis: SF, SW_p, OFFSET or SI.',
    'Файлы 1r/1i короче размера, указанного в procs.': '1r/1i are shorter than the size specified in procs.',
    'В обработанном спектре есть нечисловые значения.': 'Processed spectrum contains nonfinite values.',
    'Некорректные PHC0/PHC1 в procs.': 'Invalid PHC0/PHC1 in procs.',
    'Обрезанные pdata (STSR/STSI/FTSIZE) пока не поддерживаются: сохраните полный спектр в TopSpin или откройте raw, чтобы не исказить шкалу ppm.':
        'Cropped pdata (STSR/STSI/FTSIZE) is not supported yet. Save a full spectrum in TopSpin or open raw to preserve the ppm axis.',
    'Для интегрирования нужны конечные одномерные массивы одинаковой длины.': 'Integration requires finite 1D arrays of equal length.',
    'Шкала интегрирования должна быть строго монотонной без повторов.': 'Integration axis must be strictly monotonic without duplicates.',
    'Для интегрирования нужны две различные границы low < high.': 'Integration requires two distinct bounds low < high.',
    'Область интегрирования выходит за диапазон спектра.': 'Integration region is outside the spectrum.',
    'Spintegrate — анализ спектров ЯМР': 'Spintegrate — NMR spectrum analysis',
    'Загрузить настройки JSON': 'Load JSON settings', 'Сохранить настройки JSON': 'Save JSON settings',
    'Один спектр': 'Single spectrum', 'Много спектров': 'Batch analysis',
    'Открыть Bruker…': 'Open Bruker…', 'Открыть NPZ…': 'Open NPZ…', 'Демо': 'Demo',
    'Аподизация / базовая линия…': 'Apodization / baseline…', 'Выполнить анализ': 'Run analysis',
    'Запомнить → серия': 'Use for batch →', 'Спектр не загружен': 'No spectrum loaded',
    'Обработка': 'Processing', 'Области': 'Regions', 'Подгонка': 'Fitting', 'Результат': 'Results',
    'Фаза': 'Phase', 'Без коррекции': 'No correction',
    'Привязать к выделенному сигналу': 'Reference to selected signal',
    'Выделите мышью окно одного референсного сигнала. Привязка сохранит его текущую ppm и будет находить этот сигнал заново в каждом спектре серии. Режим «Из метаданных» сохраняет отдельную шкалу каждого файла.':
        'Select one reference signal with the mouse. Referencing retains its current ppm and locates the signal anew in each batch spectrum. Metadata mode keeps each file’s own scale.',
    'Выделите окно одного референсного сигнала на графике.': 'Select one reference signal window on the plot.',
    'Окно референса должно содержать не менее трёх точек.': 'The reference window must contain at least three points.',
    'Определяю референс по выбранному спектру…': 'Determining the reference from the selected spectrum…',
    'Привязка задана. При необходимости уточните «Референс, ppm», затем нажмите «Запомнить → серия».':
        'Reference set. Adjust Reference, ppm if needed, then click Use for batch.',
    'Привязка серии: шкала каждого файла, без автоматического выравнивания.':
        'Batch referencing: each file’s own scale, without automatic alignment.',
    'Повторить автофазировку': 'Recalculate automatic phase',
    'Фаза ещё не определена.': 'Phase has not been determined.',
    'Для автофазировки выберите ACME или peak_minima.': 'Choose ACME or peak_minima for automatic phasing.',
    'Автокоррекция фазы вернула некорректные значения.': 'Automatic phasing returned invalid values.',
    'Автофаза определяется один раз без дополнительного LB. Изменение аподизации не запускает новый поиск. В режиме abs используется модуль спектра после FFT.':
        'Automatic phase is determined once without additional LB. Changing apodization does not repeat the search. The abs mode uses the magnitude of the spectrum after FFT.',
    'Начальная фаза P0, °': 'Initial P0, °', 'Начальная фаза P1, °': 'Initial P1, °',
    'Окно peak_minima, точки': 'peak_minima window, points', 'Привязка ppm': 'ppm referencing',
    'Из метаданных Bruker': 'Bruker metadata', 'Самый сильный пик': 'Strongest peak',
    'Пик в заданном ppm-окне': 'Peak in ppm window', 'Референс, ppm': 'Reference, ppm',
    'Окно референса: от': 'Reference window: from', 'Окно референса: до': 'Reference window: to',
    'Сдвиг шкалы, ppm': 'ppm offset', 'Удалить цифровой фильтр': 'Remove digital filter',
    'P0/P1 — старт автоматического фазирования. «Без коррекции» показывает реальную часть FFT.\nLB настраивается в отдельном окне.':
        'P0/P1 are initial values for automatic phasing. “No correction” displays the real FFT.\nSet LB in the apodization window.',
    'Threshold (высота пика)': 'Threshold (peak height)',
    'Абсолютная высота после локальной коррекции базовой линии.': 'Absolute height after local baseline correction.',
    'Разделение, точки': 'Min. separation, points', 'Искать и отрицательные пики': 'Include negative peaks',
    'Включает поиск положительных и отрицательных пиков.': 'Detect both positive and negative peaks.',
    'Initial FWHM, Гц': 'Initial FWHM, Hz', 'Минимум FWHM, Гц': 'Min. FWHM, Hz',
    'Максимум FWHM, Гц': 'Max. FWHM, Hz', 'Лимит вычислений / попытку': 'Evaluations per attempt',
    'Попытки с разными ширинами': 'Width initialization attempts', 'Максимум пиков / область': 'Max. peaks per region',
    'Функция ошибки': 'Loss function', 'Предупреждать при RMSE >': 'Warn when RMSE >',
    'Компенсация: порог 0…1': 'Cancellation threshold, 0…1',
    'Закреплять стартовые знаки пиков': 'Keep initial peak signs',
    'В знаковом режиме знак каждой линии берётся из начальной высоты пика после коррекции базы.':
        'With signed fitting, each line keeps the sign of its initial baseline-corrected height.',
    'Помечать интегралы при компенсации': 'Flag integrals affected by cancellation',
    'При сильной компенсации затронутые интегралы получают NaN. Подгонка остаётся доступной.':
        'Severe cancellation marks affected integrals as NaN. The fit remains available for review.',
    'Центры фиксированы по peak-picking.\nШирина модели = HWHM (ppm); старт = max(LB, initial FWHM) / (2 × SFO1).\nИнтеграл = Σ A × HWHM; полная площадь Лоренца = π × этот интеграл.':
        'Peak-picked centers are fixed.\nModel width = HWHM (ppm); initial width = max(LB, initial FWHM) / (2 × SFO1).\nIntegral = Σ A × HWHM; full Lorentzian area = π × this integral.',
    'Сигнал': 'Signal', 'Сохранить пики и интегралы CSV…': 'Export peaks and integrals CSV…',
    'Сохранить файл подгонки .spfit…': 'Save fitted spectrum .spfit…',
    'После анализа здесь появятся остаток, ограничения ширин, сходимость и обнаруженные пары компенсирующихся линий.':
        'Residuals, width limits, convergence and cancelling component pairs will appear here after analysis.',
    'Во вкладке «Области» выберите режим, затем выделите диапазон мышью на графике.':
        'Choose a mode in Regions, then drag across a plot to select a range.',
    '1. Сохраните области для базовой линии и подгонки.\n2. Внутри них сохраните области интегрирования.':
        '1. Save regions for baseline correction and fitting.\n2. Save integration regions inside them.',
    'Интеграл': 'Integral', 'Имя': 'Name', 'Границы ppm': 'ppm bounds',
    'Обработка для интеграла': 'Parent fitting region', 'Сохранить область': 'Save region',
    'Изменить выбранную': 'Update selected', 'База': 'Baseline',
    'Удалить область обработки': 'Delete fitting region', 'Удалить область интегрирования': 'Delete integration region',
    'Выделение мышью заполняет границы. Область сохраняется кнопкой. Границы можно вводить вручную в любом порядке.\nБазовая линия применяется только в сохранённых областях обработки.':
        'Dragging fills the bounds; click Save region to keep them. Bounds can also be entered in either order.\nBaseline correction is limited to saved fitting regions.',
    'Цвет области…': 'Region color…', 'Цвет интегрирования': 'Integration color',
    'Повторение анализа с сохранёнными параметрами': 'Batch processing with saved settings',
    'Нажмите «Запомнить → серия» во вкладке одного спектра или загрузите JSON.':
        'Click “Use for batch” in Single spectrum or load JSON settings.',
    'Папка серии': 'Dataset folder', 'CSV результата': 'Output CSV', 'Выбрать…': 'Browse…',
    'Искать эксперименты во вложенных папках': 'Search subfolders',
    'Показать найденные спектры': 'List spectra', 'Анализировать серию → CSV': 'Analyze batch → CSV',
    'Остановить после текущего спектра': 'Stop after current spectrum', 'Создать демо-серию…': 'Create demo dataset…',
    'Показать фит выбранного спектра': 'Review selected fit', 'Открыть результаты CSV…': 'Open results CSV…',
    'Открыть файл подгонки .spfit…': 'Open fit file .spfit…', 'Номер спектра': 'Spectrum number',
    'Визуализация': 'Visualization', 'Открыть папку .spfit…': 'Open .spfit folder…',
    'Визуализация_MF': 'Visualization_MF',
    'Подписи осей…': 'Axis labels…', 'Подписи осей': 'Axis labels', 'Ось X': 'X axis', 'Ось Y': 'Y axis',
    'Новая метрика': 'New metric', 'Имя метрики': 'Metric name', 'Формула': 'Formula',
    'Добавить метрику': 'Add metric', 'Пример формулы: =(A/B)*100': 'Example formula: =(A/B)*100',
    'Введите имя метрики.': 'Enter a metric name.', 'Имя метрики уже используется.': 'This metric name is already in use.',
    'Введите формулу длиной от 1 до 256 символов.': 'Enter a formula of 1–256 characters.',
    'Проверьте формулу, скобки и знаки операций.': 'Check the formula, parentheses and operators.',
    'Укажите в формуле хотя бы один столбец.': 'Reference at least one column in the formula.',
    'В формуле допустимы буквы столбцов, числа, + − * / ^ и функции abs, sqrt, ln, log10, exp.':
        'Use column letters, numbers, + − * / ^ and the functions abs, sqrt, ln, log10 or exp.',
    'Выбрать интегралы для MF…': 'Choose MF integrals…', 'Столбцы графика MF': 'MF plot columns',
    'Лоренцевские интегралы': 'Lorentzian integrals', 'Прямые интегралы': 'Direct integrals',
    'Выберите столбцы интегралов (Ctrl+щелчок для нескольких).':
        'Select integral columns (Ctrl+click to select several).',
    'Открыть график MF': 'Open MF plot', 'График MF открыт.': 'MF plot opened.',
    'Выберите хотя бы один столбец интегралов.': 'Select at least one integral column.',
    'Чтение интегралов для графика MF…': 'Reading integrals for the MF plot…',
    'Нет числовых номеров спектров с конечными интегралами в выбранных столбцах.':
        'The selected columns have no finite integrals with a numeric spectrum number.',
    'Обновить данные .spfit': 'Refresh .spfit data', 'CSV статистики': 'Statistics CSV',
    'Обновление данных .spfit…': 'Refreshing .spfit data…',
    'Данные обновлены. Прямоугольники сохранены.': 'Data refreshed. Rectangles kept.',
    'Построить ящики и сохранить CSV': 'Plot boxes and save CSV', 'Ящики с усами': 'Box plots',
    'Выбранные прямоугольники': 'Saved rectangles', 'Удалить прямоугольник': 'Remove rectangle',
    'Значение': 'Value', 'Столбцы': 'Columns', 'Точек': 'Points',
    'Значение интеграла': 'Integral value', 'Числовое значение области': 'Assigned region value',
    'Перетащите мышь по графику, чтобы выделить прямоугольник.': 'Drag on the plot to select a rectangle.',
    'Точки для статистики': 'Points for statistics', 'Все точки в прямоугольнике': 'All points in the rectangle',
    'Только выбранный столбец': 'Selected column only', 'Группа столбцов': 'Group of columns',
    'Отдельный ящик для каждого столбца': 'Separate box for each column',
    'Введите числовое значение области.': 'Enter a numeric value for the region.',
    'Задайте конечное число и прямоугольник ненулевого размера.': 'Enter a finite number and draw a nonempty rectangle.',
    'Выберите столбцы для указанного режима отбора.': 'Select the columns required by the filter.',
    'В прямоугольнике нет точек выбранных столбцов.': 'The rectangle contains no points from the selected columns.',
    'В выделенных прямоугольниках нет точек.': 'The saved rectangles contain no points.',
    'Выделите хотя бы один прямоугольник.': 'Select at least one rectangle.',
    'Сначала выберите путь для CSV статистики.': 'Choose the statistics CSV path first.',
    'Расчёт статистики…': 'Calculating statistics…',
    'Область интегрирования:': 'Integration region:',
    'В этой области обработки нет интегралов.': 'This processing region has no integrals.',
    'Обновить': 'Refresh', 'Включая вложенные папки': 'Include subfolders',
    'Источник': 'Source', 'Файл .spfit': '.spfit file',
    'Есть предупреждения': 'Warnings', 'Ошибка': 'Error', 'Неизвестно': 'Unknown',
    'Выберите папку с сохранёнными файлами .spfit.': 'Select a folder containing saved .spfit files.',
    'Папка с файлами .spfit': 'Folder with .spfit files',
    'Чтение файлов .spfit…': 'Reading .spfit files…',
    'В папке нет файлов .spfit.': 'No .spfit files in the folder.',
    'ID спектра': 'Spectrum ID', 'Статус': 'Status',
    'Каждый спектр обрабатывается независимо. Ошибки не останавливают серию; недостоверные интегралы записываются как NaN. CSV: номер спектра и отдельные числовые колонки областей. Для проверки фита выберите строку и нажмите «Показать фит». Рядом сохраняются JSON и папка .fits с файлами .spfit.':
        'Spectra are processed independently. Errors do not stop the batch; invalid integrals are NaN. CSV contains numeric region columns. Select a spectrum and click Review selected fit. JSON files and a .fits folder are saved alongside it.',
    'Откройте папку эксперимента Bruker или демонстрационный спектр.': 'Open a Bruker experiment folder or the demo spectrum.',
    'Параметры или области изменились. Выполните анализ заново.': 'Settings or regions changed. Run the analysis again.',
    'Папка эксперимента с fid и acqus': 'Experiment folder containing fid and acqus',
    'Загрузка FID…': 'Loading FID…', 'Синтетический спектр': 'Synthetic spectrum',
    'Обновляю спектр и локальную базовую линию…': 'Updating spectrum and local baseline…',
    'Выберите области для анализа.': 'Select regions for analysis.',
    'Выберите область в соответствующей таблице.': 'Select a region in the corresponding table.',
    'Удалить область': 'Delete region', 'Сначала загрузите спектр.': 'Load a spectrum first.',
    'Предыдущая подгонка ещё выполняется.': 'The previous fit is still running.',
    'Подгонка областей… Интерфейс доступен; изменение параметров отменит показ старого результата.':
        'Fitting regions… Changing settings will discard the pending result.',
    'Настройки JSON': 'JSON settings', 'Сначала выполните анализ с текущими параметрами.': 'Run the analysis with the current settings first.',
    'Подгонка Spintegrate': 'Spintegrate fit', 'Корневая папка серии': 'Dataset root folder',
    'Папка для синтетической демо-серии': 'Folder for synthetic demo data',
    'Демо-файлы уже существуют. Выберите другую папку.': 'Demo files already exist. Choose another folder.',
    'Создана синтетическая серия из четырёх FID.': 'Created four synthetic FIDs.',
    'Дождитесь загрузки открываемого CSV перед запуском новой серии.': 'Wait for the CSV to finish loading before starting a batch.',
    'Сначала «Запомнить → серия» или загрузить JSON настроек.': 'Click Use for batch or load JSON settings first.',
    'Спектры не найдены.': 'No spectra found.', 'Выберите путь .csv в существующей папке.': 'Choose a .csv path in an existing folder.',
    'Заменить результаты?': 'Replace results?',
    'CSV, JSON или папка .fits уже существуют. Заменить результаты и файлы подгонок с совпадающими номерами?':
        'CSV, JSON or .fits already exists. Replace results and fit files with matching numbers?',
    'Двойной щелчок по строке открывает сохранённую подгонку. Для просмотра после перезапуска используйте «Открыть результаты CSV…».':
        'Double-click a row to review its saved fit. Use Open results CSV to reopen results later.',
    'Дождитесь окончания или остановите текущую серию перед открытием другого CSV.': 'Finish or stop the current batch before opening another CSV.',
    'Открыть CSV вместе с JSON и папкой .fits': 'Open CSV with its JSON files and .fits folder',
    'Результаты Spintegrate': 'Spintegrate results', 'Чтение результатов серии…': 'Loading batch results…',
    'Открыть сохранённую подгонку без повторного расчёта': 'Open saved fit without recalculation',
    'Загрузка сохранённой подгонки…': 'Loading saved fit…', 'Сначала выберите спектр в таблице серии.': 'Select a spectrum in the batch table first.',
    'Файл .spfit не найден и исходный спектр недоступен. Откройте сохранённый .spfit или верните исходный FID для старой серии.':
        'The .spfit file and original spectrum are unavailable. Open a saved .spfit or restore the original FID.',
    'Для этой серии нет сохранённого фита. Повторный расчёт по её сохранённым настройкам…': 'No saved fit is available. Recalculating with the batch recipe…',
    'Открыто окно проверки подгонки. Настройки одиночного анализа не изменены.': 'Fit review opened. Single-spectrum settings are preserved.',
    'Закрыть Spintegrate': 'Close Spintegrate', 'Серия выполняется. Остановить после текущего спектра и закрыть окно?':
        'A batch is running. Stop after the current spectrum and close?',
    'Область обработки:': 'Fitting region:', 'Сохранить картинку PNG…': 'Export figure…',
    'Экспорт картинки…': 'Export figure…', 'Обзор подгонки': 'Fit review',
    'Аподизация и локальная базовая линия': 'Apodization and local baseline',
    'Аподизация (экспоненциальная)': 'Exponential apodization', 'LB = добавочное уширение FWHM, Гц': 'LB = additional FWHM broadening, Hz',
    'Сравнение с LB=0 при тех же прочих настройках.\nГрафик обновляется после короткой паузы.':
        'Compared with LB=0 and otherwise identical settings.\nThe preview updates after a short pause.',
    'Базовая линия выбранной области': 'Selected region baseline', 'Метод': 'Method',
    'Максимум итераций': 'Maximum iterations', 'Допуск tol': 'Tolerance',
    'Полуокно SNIP / mor': 'SNIP / mor half-window', 'Сглаживание SNIP, точки': 'SNIP smoothing, points',
    'Степень modpoly / imodpoly': 'modpoly / imodpoly order',
    'Взять базу из выбранной области': 'Load selected region settings', 'Применить к выбранной области': 'Apply to selected region',
    'Применить ко всем областям': 'Apply to all regions',
    'Изменения сразу сохраняются для выбранной области и новых областей. В JSON сохраняются только метод и параметры; базовая линия рассчитывается заново для каждого спектра. Для остальных областей нажмите «Применить ко всем областям».':
        'Changes are saved immediately for the selected region and new regions. JSON stores only the method and parameters; the baseline is calculated anew for each spectrum. Use Apply to all regions for the other regions.',
    'Выберите сохранённую область в главном окне.': 'Select a saved region in the main window.',
    'Сначала сохраните область обработки.': 'Save a fitting region first.',
    'Аподизация: текущая область': 'Apodization: selected region', 'Аподизация: весь спектр': 'Apodization: full spectrum',
    'Исходная область': 'Original region', 'После коррекции': 'Corrected data',
    'Предпросмотр готов; база применяется только внутри выбранной области.': 'Preview ready; baseline correction is limited to the selected region.',
    'Выберите сохранённую область обработки': 'Select a saved fitting region',
    'Аподизация обновлена. Сохраните область для предпросмотра базовой линии.': 'Apodization updated. Save a region to preview its baseline.',
    'Локальная базовая линия': 'Local baseline', 'Выберите сохранённую область обработки.': 'Select a saved fitting region.',
    'Весь спектр': 'Full spectrum', 'Выбранная область': 'Selected region',
    'Остаток: данные − подгонка': 'Residual: data − fit', 'Химический сдвиг (ppm)': 'Chemical shift (ppm)',
    'Интенсивность (отн. ед.)': 'Intensity (a.u.)', 'После базовой линии': 'Baseline-corrected data',
    'Сумма Лоренцев': 'Lorentzian sum', 'Peak-picking (фикс. центры)': 'Peak-picked positions (fixed)',
    'До базовой линии': 'Before baseline correction', 'Базовая линия': 'Baseline', 'Спектр': 'Spectrum',
    'сошлось': 'converged', 'НЕ СОШЛОСЬ': 'NOT CONVERGED',
    'Экспорт рисунка': 'Figure export', 'Формат': 'Format', 'Качество, DPI': 'Resolution, DPI',
    'Ширина, мм': 'Width, mm', 'Высота, мм': 'Height, mm', 'Язык рисунка': 'Figure language',
    'Как в программе': 'Use interface language', 'Русский': 'Russian', 'Компоновка': 'Layout',
    'Весь спектр + область + остаток': 'Full spectrum + region + residual',
    'Область + остаток': 'Region + residual', 'Только область': 'Region only',
    'Названия областей на рисунке': 'Show region names', 'Заголовок (необязательно)': 'Title (optional)',
    'Сохранить рисунок…': 'Save figure…', 'Отмена': 'Cancel',
    'SVG — векторный формат; DPI влияет на PNG и TIFF.': 'SVG is vector-based; DPI affects PNG and TIFF.',
    'Цвет области должен быть задан как #RRGGBB.': 'Region color must use #RRGGBB format.',
    'Язык должен быть ru или en.': 'Language must be ru or en.',
    'Неверный формат или компоновка рисунка.': 'Invalid figure format or layout.',
    'DPI должен быть целым числом от 72 до 2400.': 'DPI must be an integer from 72 to 2400.',
    'Ширина и высота рисунка должны быть от 40 до 500 мм.': 'Figure width and height must be between 40 and 500 mm.',
    'Рисунок превышает 80 мегапикселей. Уменьшите размер или DPI.': 'Figure exceeds 80 megapixels. Reduce dimensions or DPI.',
    'Пики выше threshold не найдены; интеграл = 0.': 'No peaks exceed the threshold; integral = 0.',
    'Демонстрационные синтетические данные.': 'Synthetic demonstration data.',
    'abs спектра: форма magnitude-пика отличается от чистого Лоренца.': 'Magnitude peak shapes differ from absorption Lorentzians.',
    'abs(FID) до FFT: фазовая/частотная информация FID потеряна.': 'abs(FID) before FFT discards FID phase/frequency information.',
    'Референс = самый сильный пик: проверяйте идентичность сигнала в серии.': 'Reference is the strongest peak; verify its identity across the batch.',
    'Цифровой фильтр отсутствует по метаданным; удаление пропущено.': 'Metadata indicates no digital filter; removal skipped.',
    'Удаление цифрового фильтра отключено.': 'Digital-filter removal is disabled.',
    'Одна или несколько ширин достигли границы ограничений.': 'One or more widths reached their bounds.',
    'Амплитуда компоненты превышает максимум данных более чем в 5 раз.': 'A component amplitude exceeds the data maximum by more than fivefold.',
    'Неизвестный режим фазирования/abs.': 'Unknown phase/abs mode.', 'Неизвестный режим привязки ppm.': 'Unknown ppm reference mode.',
    'Аподизация LB должна быть >= 0 Гц.': 'Apodization LB must be >= 0 Hz.',
    'Окно peak_minima должно быть положительным.': 'peak_minima window must be positive.',
    'Неверное окно референса.': 'Invalid reference window.', 'Threshold должен быть положительным.': 'Threshold must be positive.',
    'Ширины: 0 < min < max; initial > 0.': 'Widths require 0 < min < max and initial > 0.',
    'Лимиты оптимизации и число точек должны быть >= 1.': 'Optimization limits and point counts must be >= 1.',
    'Неверные пороги диагностики.': 'Invalid diagnostic thresholds.',
    'Сохраните области обработки и интегрирования.': 'Save fitting and integration regions first.',
    'Имена областей обработки должны быть уникальны.': 'Fitting-region names must be unique.',
    'Имена интегралов должны быть уникальны.': 'Integral names must be unique.',
    'Настройки должны содержать конечные числа.': 'Settings must contain finite numbers.',
    'Неподдерживаемая версия настроек.': 'Unsupported settings version.',
    'Некорректные параметры базовой линии.': 'Invalid baseline parameters.',
    'Поддерживаются только одномерные Bruker FID.': 'Only one-dimensional Bruker FIDs are supported.',
    'Нужен конечный одномерный FID длиной >= 16 точек.': 'A finite 1D FID with at least 16 points is required.',
    'Неверные SFO1/SW_h/O1 в метаданных.': 'Invalid SFO1/SW_h/O1 metadata.',
    'Окно референса находится вне спектра.': 'Reference window is outside the spectrum.',
    'После обработки появились нечисловые значения.': 'Processing produced nonfinite values.',
    'Область должна содержать >= 8 точек с возрастающей ppm-шкалой.': 'A region needs at least 8 points on an increasing ppm scale.',
    'Коррекция базовой линии вернула нечисловые значения.': 'Baseline correction produced nonfinite values.',
    'Максимальная ширина меньше цифрового разрешения спектра.': 'Maximum width is below the spectral digital resolution.',
    'Выберите существующую папку серии.': 'Choose an existing dataset folder.',
    'Не найдены папки с fid + acqus или демонстрационные .npz.': 'No fid + acqus folders or demo .npz files found.',
    'Неподдерживаемый формат файла подгонки.': 'Unsupported saved-fit format.',
    'Повреждена шкала спектра в файле подгонки.': 'Invalid spectrum axis in saved-fit file.',
    'Неверный список областей в файле подгонки.': 'Invalid region list in saved-fit file.',
    'В CSV отсутствуют столбцы spectrum_number / spectrum_id.': 'CSV is missing spectrum_number / spectrum_id columns.',
    'Подробная диагностика недоступна.': 'Detailed diagnostics are unavailable.',
    'не сохранён': 'not saved', 'Готово': 'Finished', 'Остановлено': 'Stopped',
    'Loss: linear или soft_l1.': 'Loss must be linear or soft_l1.',
    'Zero filling: 1, 2, 4 или 8.': 'Zero filling must be 1, 2, 4 or 8.',
    'peak_minima: недостаточно точек около максимума. Уменьшите окно peak_minima или выберите ACME.':
        'peak_minima: too few points around the maximum. Reduce the window or use ACME.',
    'Автокоррекция фазы достигла лимита оптимизации; проверьте фазу вручную.':
        'Automatic phasing reached its optimization limit; inspect the phase.',
    'Имена spectrum_number и spectrum_id зарезервированы для столбцов CSV.':
        'spectrum_number and spectrum_id are reserved CSV column names.',
    ' №     ppm (фикс.)   A            HWHM ppm     A×HWHM': ' #     ppm (fixed)   A            HWHM ppm     A×HWHM',
    ' №       ppm (фикс.)       A            HWHM ppm        A×HWHM': ' #       ppm (fixed)       A            HWHM ppm        A×HWHM',
}

# Capture already-formatted arguments without changing user-controlled names.
TEMPLATES = {
    'Неизвестный столбец: {column}': 'Unknown column: {column}',
    'Не удалось прочитать папку .spfit: {error}': 'Cannot read .spfit folder: {error}',
    'Файлов .spfit: {n}. Ошибок чтения: {errors}.': '.spfit files: {n}. Unreadable: {errors}.',
    'Страница {current} из {total}': 'Page {current} of {total}',
    'Точек на графике: {count}. Архивов без числового номера: {nonnumeric}.':
        'Plotted points: {count}. Archives without a numeric spectrum number: {nonnumeric}.',
    'Следующий отбор: {rule}': 'Next selection: {rule}',
    'Статистика сохранена: {path}': 'Statistics saved: {path}',
    'Постоянная фаза: P0={p0}°, P1={p1}°; источник: {source}. Автофаза в серии отключена.':
        'Fixed phase: P0={p0}°, P1={p1}°; source: {source}. No automatic phasing in the batch.',
    'Фаза для серии зафиксирована: P0={p0}°, P1={p1}°. Автофаза повторяться не будет.':
        'Batch phase captured: P0={p0}°, P1={p1}°. Automatic phasing will not run again.',
    'Фаза серии фиксирована: P0={p0}°, P1={p1}°.': 'Fixed batch phase: P0={p0}°, P1={p1}°.',
    '{name}: {n} пиков': '{name}: {n} peaks',
    '{name}: сначала отметьте ручные пики.': '{name}: mark manual peaks first.',
    '{name}: ручные пики должны быть уникальными и строго внутри области.': '{name}: manual peaks must be unique and strictly inside the region.',
    '{name}: число ручных пиков превышает лимит {n}.': '{name}: manual peak count exceeds the limit {n}.',
    'Начальные ppm: {values}': 'Initial ppm: {values}',
    'Ручных пиков: {n}; допуск центра ±{ppm} ppm. Центры, амплитуды и ширины оптимизируются. Выравнивание серии — по выбору; интеграл = Σ A × HWHM.':
        'Manual peaks: {n}; center tolerance ±{ppm} ppm. Centers, amplitudes and widths are optimized. Batch alignment is optional; integral = Σ A × HWHM.',
    'Рецепт: {n} областей обработки, {m} интегралов.': 'Recipe: {n} processing regions, {m} integrals.',
    'Опора: {ppm} ppm': 'Pivot: {ppm} ppm',
    'Ручная фаза P0={p0}°, P1={p1}°; опора {ppm} ppm. Ctrl — точно; Shift — P1.':
        'Manual P0={p0}°, P1={p1}°; pivot {ppm} ppm. Ctrl: fine; Shift: P1.',
    'Выравнивание к первому спектру: {mode}; максимум {ppm} ppm.': 'Alignment to first spectrum: {mode}; maximum {ppm} ppm.',
    'Привязка серии: референс {ppm} ppm; режим {mode}.': 'Batch referencing: reference {ppm} ppm; mode {mode}.',
    'Окно поиска референса: {low}…{high} ppm.': 'Reference search window: {low}…{high} ppm.',
    'Фаза P0={p0}°, P1={p1}°. Сохраняется при изменении LB.':
        'Phase P0={p0}°, P1={p1}°. Retained when LB changes.',
    'Режим анализа: {message}': 'Analysis method: {message}',
    'Источник спектра: {source}': 'Spectrum source: {source}',
    '{name}: прямое интегрирование, точек {n}': '{name}: direct integration, {n} points',
    'Сохранено областей интегрирования: {n}. Численный интеграл: интенсивность × ppm.':
        'Saved integration regions: {n}. Numerical integral: intensity × ppm.',
    'Сохранены CSV интегралов и JSON настроек: {path}': 'Saved integrals CSV and settings JSON: {path}',
    'Проверка интегрирования — {name}': 'Integration review — {name}',
    'Интеграл {name}: {value} (интенсивность × ppm)': 'Integral {name}: {value} (intensity × ppm)',
    '{name} · {low}–{high} ppm · Интеграл: {value} (интенсивность × ppm)':
        '{name} · {low}–{high} ppm · Integral: {value} (intensity × ppm)',
    '{name} · {low}–{high} ppm · Интеграл: {value} (Σ A × HWHM)':
        '{name} · {low}–{high} ppm · Integral: {value} (Σ A × HWHM)',
    'Не найдены 1r и procs для обработки pdata/{procno}: {path}': 'Missing 1r and procs for pdata/{procno}: {path}',
    'Не найдены 1r/procs для обработки pdata/{procno}.': 'No 1r/procs found for pdata/{procno}.',
    'Проверьте значение поля «{field}».': 'Check the value of “{field}”.',
    'Серия: {n}/{total}, {source} — {status}': 'Batch: {n}/{total}, {source} — {status}',
    'Спектр готов. LB={lb} Гц; P0/P1={phases}°. {message}': 'Spectrum ready. LB={lb} Hz; P0/P1={phases}°. {message}',
    'Выбрано {low}…{high} ppm. Нажмите «Сохранить область».': 'Selected {low}…{high} ppm. Click Save region.',
    'Также удалить {n} связанных областей интегрирования?': 'Also delete {n} linked integration regions?',
    'Статус: {value}': 'Status: {value}', 'Статус спектра: {value}': 'Spectrum status: {value}',
    '{name}: {n} пиков; сошлось={value}': '{name}: {n} peaks; converged={value}',
    'Анализ завершён: {status}. Подробная диагностика во вкладке «Результат».': 'Analysis finished: {status}. See Results for diagnostics.',
    'Настройки и области сохранены: {path}': 'Settings and regions saved: {path}',
    'Параметры запомнены для серии. Последующие изменения одиночного анализа не изменят этот снимок.':
        'Batch recipe saved. Subsequent single-spectrum edits will not change it.',
    'Запомнено: {regions} областей обработки, {integrals} интегралов; фаза={phase}; LB={lb} Гц; threshold={threshold}. Центры и амплитуды определяются заново в каждом спектре.':
        'Recipe: {regions} fitting regions, {integrals} integrals; phase={phase}; LB={lb} Hz; threshold={threshold}. Peaks are detected independently in each spectrum.',
    'Сохранены CSV пиков, CSV интегралов и JSON настроек: {path}': 'Saved peak CSV, integral CSV and settings JSON: {path}',
    'Сохранён файл подгонки: {path}': 'Saved fit: {path}', 'Найдено {n} спектров:': 'Found {n} spectra:',
    '{state}: {n} спектров; CSV: {path}': '{state}: {n} spectra; CSV: {path}',
    'Ошибок: {n}; предупреждений: {m}.': 'Errors: {n}; warnings: {m}.',
    'Файл подгонки: {path}': 'Fit file: {path}',
    'Загружено {n} спектров из {path}. Выберите строку для проверки подгонки.': 'Loaded {n} spectra from {path}. Select a row to review a fit.',
    'Сохранённая подгонка: {path}': 'Saved fit: {path}',
    'ПОВТОРНЫЙ РАСЧЁТ из исходного спектра: {path}': 'RECALCULATED from original spectrum: {path}',
    'Проверка фита Лоренцами — {name}': 'Lorentzian fit review — {name}',
    'Исходный спектр: {path}': 'Original spectrum: {path}',
    'Интеграл {name}: {value} (Σ A × HWHM)': 'Integral {name}: {value} (Σ A × HWHM)',
    'RMSE: {rmse}; сошлось: {value}; nfev: {nfev}': 'RMSE: {rmse}; converged: {value}; nfev: {nfev}',
    'Картинка подгонки сохранена: {path}': 'Figure saved: {path}',
    'Настройки базовой линии сохранены для: {names}': 'Baseline settings saved for: {names}',
    'LB = {lb} Гц': 'LB = {lb} Hz', 'База: {method}': 'Baseline: {method}',
    '{name}: {n} пиков; {state}': '{name}: {n} peaks; {state}',
    '{n} пиков; {state}': '{n} peaks; {state}',
    'Размер: {w} × {h} пикселей': 'Size: {w} × {h} pixels',
    'Размер: {w} × {h} мм (вектор)': 'Size: {w} × {h} mm (vector)',
    'Рисунок сохранён: {path}': 'Figure saved: {path}',
    'Большой остаток: относительный RMSE={value}.': 'Large residual: relative RMSE={value}.',
    'Параметры плохо различимы: condition={value}.': 'Poorly identifiable parameters: condition={value}.',
    'Взаимная компенсация противоположных линий: {pairs}': 'Opposite-sign component cancellation: {pairs}',
    'Суммарная компенсация линий {value}.': 'Total component cancellation: {value}.',
    '{name}: границы области выходят за ppm-диапазон спектра.': '{name}: region bounds are outside the spectrum.',
    '{name}: недостаточно точек для {n} параметров.': '{name}: insufficient data points for {n} parameters.',
    '{name}: область интегрирования должна лежать внутри {parent}.': '{name}: integration region must be inside {parent}.',
    'Не удалось прочитать файл подгонки: {error}': 'Cannot read saved fit: {error}',
    'Не удалось сохранить файл подгонки: {error}': 'Cannot save fit file: {error}',
    '{name}: нужно две различные конечные границы.': '{name}: two different finite bounds are required.',
    '{name}: нужны две различные конечные границы.': '{name}: two different finite bounds are required.',
    '{name}: найдено {n} пиков (лимит {limit}). Повысьте threshold/разделение или сузьте область.':
        '{name}: found {n} peaks (limit {limit}). Increase threshold/separation or narrow the region.',
    '{method}: базовая линия не достигла tol={tol}.': '{method}: baseline did not reach tol={tol}.',
    'Все попытки подгонки завершились ошибкой: {error}': 'All fit attempts failed: {error}',
    'Неизвестный метод базовой линии: {method}': 'Unknown baseline method: {method}',
    'Несогласованные массивы области {name}.': 'Inconsistent arrays for region {name}.',
    'Повреждён массив {name} в файле подгонки.': 'Invalid array {name} in saved-fit file.',
    'Для просмотра CSV нужен сохранённый рецепт рядом с ним: {path}. Можно также открыть отдельный файл .spfit без CSV и JSON.':
        'CSV review requires its recipe alongside it: {path}. A standalone .spfit can be opened without CSV or JSON.',
    'Неверное значение интеграла «{name}» в строке {n}.': 'Invalid integral “{name}” in row {n}.',
}
EN.update({
    'Интеграл выбранной области': 'Selected region integral', 'Применить отбор': 'Apply selection',
    'Точка сигнала': 'Signal point', 'Область интегрирования, ppm': 'Integration region, ppm',
    'От': 'From', 'До': 'To', 'abs комплексного спектра': 'Complex spectrum abs',
    'Весь спектр': 'Full spectrum', 'Знаковый интеграл': 'Signed integral',
    'Выделите ppm-окно на верхнем графике. Можно перетаскивать его границы.':
        'Drag a ppm interval on the upper plot. Drag its handles to adjust the bounds.',
    'Масштаб просмотра': 'Display scale', 'Сохранять масштаб между спектрами': 'Keep scale between spectra',
    'Нормировать только предпросмотр': 'Normalize preview only', 'Уместить оба графика': 'Fit both plots',
    'Допустимый диапазон метрики (ось Y)': 'Allowed metric range (Y axis)',
    'Колесо: Y; Ctrl+колесо: X; Shift+колесо: сдвиг; двойной щелчок: сброс.':
        'Wheel: Y; Ctrl+wheel: X; Shift+wheel: pan; double-click: reset.',
    'Просмотр без выравнивания': 'Preview without alignment', 'Относительная интенсивность': 'Relative intensity',
    'Задайте обе границы ppm или выберите весь спектр.': 'Enter both ppm bounds or select the full spectrum.',
    'Нижняя граница ppm должна быть меньше верхней.': 'The lower ppm bound must be below the upper bound.',
    'Выравнивание изменилось. Пересчитайте метрику.': 'Alignment changed. Recalculate the metric.',
    'RG из acqus. Выравнивание при отборе и просмотре отключено.':
        'RG from acqus. Alignment is disabled for screening and preview.',
    'Интеграл после локальной базы из рецепта. Выравнивание — по флажку серии; предпросмотр без выравнивания.':
        'Integrate after the recipe’s local baseline. Alignment follows the batch checkbox; preview is unaligned.',
    'Локальная база из рецепта': 'Local baseline from recipe', 'Фиксированная фаза': 'Fixed phase',
    'Знаковая интенсивность в точке ppm, после локальной базы. Выравнивание при отборе и просмотре отключено.':
        'Signed intensity at a ppm point, after its local baseline. Screening and preview are unaligned.',
    'Отсортировать спектры…': 'Select spectra…', 'Снять отбор': 'Clear selection',
    'Отбор спектров перед анализом': 'Select spectra before analysis',
    'Критерий отбора': 'Selection criterion', 'Рассчитать метрику': 'Calculate metric',
    'RG приёмника': 'Receiver gain RG', 'Интеграл abs всего спектра': 'Full-spectrum abs integral',
    'Интенсивность выбранного сигнала': 'Selected signal intensity',
    'Предпросмотр спектра': 'Spectrum preview', 'Показать спектр': 'Show spectrum',
    'Частота сигнала, ppm': 'Signal position, ppm',
    'Для выбора частоты щёлкните по спектру.': 'Click the spectrum to select the signal position.',
    'Допустимые значения: от': 'Allowed values: from',
    'Пустая граница — без ограничения.': 'Leave a bound empty for no limit.',
    'Анализировать только выбранные': 'Use selected spectra for analysis',
    'Выделите диапазон по оси Y на нижнем графике. Границы включаются. Метрики будут пересчитаны при запуске серии.':
        'Drag vertically on the lower plot to select a Y range. Bounds are inclusive. Metrics are recalculated when the batch starts.',
    'Предподготовка спектров и расчёт метрики…': 'Preprocessing spectra and calculating the metric…',
    'Расчёт метрик остановлен. Повторите расчёт перед применением отбора.':
        'Metric calculation stopped. Recalculate before applying selection.',
    'Выделите допустимый диапазон по оси Y': 'Select the allowed range on the Y axis',
    'Выберите критерий и нажмите «Рассчитать метрику».': 'Choose a criterion and click Calculate metric.',
    'Выбрано: {selected} из {total}; ошибок метрики: {errors}.':
        'Selected: {selected} of {total}; metric errors: {errors}.',
    'Папка или рецепт изменились. Откройте отбор заново.': 'The folder or recipe changed. Reopen selection.',
    'Диапазон не выбирает ни одного спектра.': 'The range selects no spectra.',
    'Отбор включён': 'Selection enabled',
    'Без отбора: анализировать все спектры.': 'No selection: analyse all spectra.',
    'Дождитесь расчёта метрик перед запуском серии.': 'Wait for metric calculation before starting the batch.',
    'Дождитесь завершения текущей операции серии.': 'Wait for the current batch operation to finish.',
    'Выберите папку серии.': 'Choose the dataset folder.',
    'Некорректные настройки отбора спектров.': 'Invalid spectrum selection settings.',
    'Параметры отбора должны быть конечными числами.': 'Selection parameters must be finite numbers.',
    'Нижняя граница отбора больше верхней.': 'The lower selection bound exceeds the upper bound.',
    'Выберите сигнал на графике или задайте его ppm.': 'Choose the signal on the plot or enter its ppm.',
    'RG отсутствует в файле NPZ.': 'RG is missing from the NPZ file.',
    'Некорректное значение RG.': 'Invalid RG value.',
    'Не найден acqus с параметром RG.': 'No acqus file containing RG was found.',
    'RG отсутствует или имеет некорректное значение.': 'RG is missing or invalid.',
    'Выбранная частота выходит за ppm-диапазон спектра.': 'The selected position is outside the spectrum ppm range.',
    'Метрика вернула нечисловое значение.': 'The metric returned a non-finite value.',
    'Для метрики abs в pdata нужен мнимый канал 1i.': 'The pdata abs metric requires the imaginary 1i channel.',
    'RG читается из acqus; перед отбором выполняется сохранённая предподготовка.':
        'RG is read from acqus; saved preprocessing is applied before selection.',
    '∫ |Scomplex| dppm по всей шкале после предподготовки. Локальная базовая линия не вычитается.':
        '∫ |Scomplex| dppm over the full processed axis. Local real baseline correction is not subtracted.',
    'Знаковая интенсивность в точке ppm, после базы содержащей её области. Для отрицательных сигналов не используйте фазу abs.':
        'Signed intensity at the selected ppm, after its region baseline correction. Do not use abs phase to detect negative signals.',
    'excluded': 'excluded',
})
_FORMATTER = string.Formatter()
_PATTERNS = []
for source, target in TEMPLATES.items():
    parts, fields = [], []
    for literal, field, _, _ in _FORMATTER.parse(source):
        parts.append(re.escape(literal))
        if field is not None:
            parts.append('(.*?)')
            fields.append(field)
    _PATTERNS.append((re.compile('^'+''.join(parts)+'$', re.DOTALL), fields, target))
_REVERSE = {value: key for key, value in EN.items()}


def canonical(text):
    return _REVERSE.get(str(text), str(text))


def tr(text, language='ru'):
    text = str(text)
    if language != 'en':
        return text
    if text in EN:
        return EN[text]
    if '\n' in text:
        return '\n'.join(tr(line, language) for line in text.split('\n'))
    for pattern, fields, target in _PATTERNS:
        match = pattern.fullmatch(text)
        if match:
            values = {k: tr(v, language) if k in {'state', 'message', 'error'} else v
                      for k, v in zip(fields, match.groups())}
            return target.format_map(values)
    if ' | ' in text:
        return ' | '.join(tr(part, language) for part in text.split(' | '))
    for prefix, translated in [('ОШИБКА: ', 'ERROR: '), ('Ошибка: ', 'Error: '),
                               ('ОПТИМИЗАЦИЯ НЕ СОШЛАСЬ: ', 'OPTIMIZATION DID NOT CONVERGE: ')]:
        if text.startswith(prefix):
            return translated + tr(text[len(prefix):], language)
    if ': ' in text:
        prefix, rest = text.split(': ', 1)
        translated = tr(rest, language)
        if translated != rest:
            return prefix + ': ' + translated
    return text


def widget_language(widget):
    while widget is not None:
        if hasattr(widget, '_spintegrate_language'):
            return widget._spintegrate_language
        widget = getattr(widget, 'master', None)
    return 'ru'


class TranslatedVar(tk.StringVar):
    def __init__(self, master, value=''):
        self.owner = master
        self.source = str(value)
        super().__init__(master=master, value=value)
        self.source = str(value)
        self.refresh()

    def set(self, value):
        self.source = str(value)
        super().set(tr(value, widget_language(self.owner)))

    def refresh(self):
        super().set(tr(self.source, widget_language(self.owner)))


def set_label(widget, text):
    widget._source_label = str(text)
    widget.configure(text=tr(text, widget_language(widget)))


def translate_widgets(widget, language):
    """Translate bound UI labels, never data cells, Entry values or region names."""
    if isinstance(widget, (tk.Tk, tk.Toplevel)):
        if not hasattr(widget, '_source_title'):
            widget._source_title = widget.title()
        widget.title(tr(widget._source_title, language))
    if isinstance(widget, ttk.LabelFrame):
        if not hasattr(widget, '_source_label'):
            widget._source_label = str(widget.cget('text'))
        widget.configure(text=tr(widget._source_label, language))
    if isinstance(widget, (ttk.Label, ttk.Button, ttk.Checkbutton, ttk.Radiobutton)):
        if not str(widget.cget('textvariable')):
            if not hasattr(widget, '_source_label'):
                widget._source_label = str(widget.cget('text'))
            widget.configure(text=tr(widget._source_label, language))
    if isinstance(widget, ttk.Notebook):
        for tab in widget.tabs():
            cache = getattr(widget, '_source_tabs', {})
            cache.setdefault(tab, widget.tab(tab, 'text'))
            widget.tab(tab, text=tr(cache[tab], language))
            widget._source_tabs = cache
    if isinstance(widget, ttk.Treeview):
        cache = getattr(widget, '_source_headings', {})
        for column in ('#0', *widget['columns']):
            if str(column).startswith('area'):
                continue  # area column headings are user-provided names
            cache.setdefault(column, widget.heading(column, 'text'))
            widget.heading(column, text=tr(cache[column], language))
        widget._source_headings = cache
    if isinstance(widget, tk.Text) and hasattr(widget, '_source_text'):
        state = str(widget.cget('state'))
        widget.configure(state='normal')
        widget.delete('1.0', 'end')
        widget.insert('1.0', tr(widget._source_text, language))
        widget.configure(state=state)
    # FieldPanel registers only label choices; parent-region combo values are data.
    if hasattr(widget, 'translate_choices'):
        widget.translate_choices(language)
    for child in widget.winfo_children():
        if isinstance(child, tk.Toplevel) and getattr(child, '_spintegrate_source_window', False):
            continue  # independent source workspaces keep their own language/settings
        translate_widgets(child, language)
