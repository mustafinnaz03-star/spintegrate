"""Excel-friendly delimited tables, with backward-compatible CSV reading."""
import csv
import locale
import os
from numbers import Real
from pathlib import Path


def decimal_separator():
    """Read Windows' user setting without changing process-wide locale in workers."""
    if os.name == 'nt':
        import ctypes
        value = ctypes.create_unicode_buffer(8)
        if ctypes.windll.kernel32.GetLocaleInfoEx(None, 0x0000000E, value, len(value)):
            return ',' if value.value == ',' else '.'
    return ',' if locale.localeconv().get('decimal_point') == ',' else '.'


class ExcelWriter:
    """UTF-16-BOM stream supplied by caller; Excel detects Unicode tabular text.

    Do not prepend sep=: Excel can lose UTF-8 detection with that directive,
    and it is unnecessary for its UTF-16 tab-delimited import path.
    """
    def __init__(self, stream, decimal=None):
        self.decimal = decimal_separator() if decimal is None else decimal
        self.writer = csv.writer(stream, delimiter='\t', lineterminator='\r\n')

    def writerow(self, values):
        def cell(value):
            if isinstance(value, Real) and not isinstance(value, (bool, int)):
                return str(value).replace('.', self.decimal)
            return value
        self.writer.writerow([cell(value) for value in values])


def open_table(path):
    """Open new Unicode Excel exports or previous UTF-8 CSVs for reading."""
    path = Path(path)
    with path.open('rb') as stream:
        prefix = stream.read(2)
    encoding = 'utf-16' if prefix in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'
    return path.open(encoding=encoding, newline='')


def table_reader(stream):
    """Read new Excel tables and legacy comma/semicolon/tab-separated files."""
    start = stream.tell()
    first = stream.readline()
    marker = first.rstrip('\r\n').lstrip('\ufeff')
    if len(marker) == 5 and marker[:4].lower() == 'sep=' and marker[4] in ',;\t':
        delimiter = marker[4]
    else:
        # A comma in a user-supplied region name can fool Sniffer when the
        # actual separator is a tab or semicolon. Prefer the stable ID columns.
        delimiter = None
        for candidate in ('\t', ';', ','):
            stream.seek(start)
            header = next(csv.reader(stream, delimiter=candidate), [])
            if {'spectrum_number', 'spectrum_id'} <= set(header):
                delimiter = candidate
                break
        if delimiter is None:
            try:
                delimiter = csv.Sniffer().sniff(first, delimiters=',;\t').delimiter
            except csv.Error:
                delimiter = ','
        stream.seek(start)
    return csv.DictReader(stream, delimiter=delimiter)


def table_number(value):
    return float(str(value).replace(',', '.'))
