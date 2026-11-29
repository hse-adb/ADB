import csv
import io
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .glottolog import GlottologResult, check_glottocode
from .rules import (
    ACTION_COLUMNS,
    COLUMN_ALIASES,
    MAX_FILE_SIZE,
    REQUIRED_COLUMNS,
    REQUIRED_VALUE_COLUMNS,
)


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str
    row: int | None = None
    column: str = ''
    value: str = ''

    def as_dict(self):
        return {
            'Строка': self.row or '',
            'Столбец': self.column,
            'Проблема': self.message,
            'Значение': self.value,
        }


@dataclass
class ValidationReport:
    issues: list[ValidationIssue] = field(default_factory=list)
    data_rows: int = 0
    columns: int = 0

    @property
    def errors(self):
        return self.issues

    @property
    def is_ready(self):
        return not self.errors

    def add(self, code, message, *, row=None, column='', value=''):
        self.issues.append(
            ValidationIssue(code, message.rstrip('.'), row, column, value)
        )

    def sort(self):
        column_order = {name: index for index, name in enumerate(REQUIRED_COLUMNS)}
        self.issues.sort(key=lambda issue: (
            issue.row is not None,
            issue.row or 0,
            column_order.get(issue.column, len(column_order)),
            issue.code,
        ))

    def to_csv(self):
        output = io.StringIO()
        writer = csv.DictWriter(
            output,
            fieldnames=['Строка', 'Столбец', 'Проблема', 'Значение'],
        )
        writer.writeheader()
        writer.writerows(issue.as_dict() for issue in self.issues)
        return output.getvalue().encode('utf-8')


def load_concepticon_ids(path=None):
    import json

    path = path or Path(__file__).resolve().parents[1] / 'ADB' / 'add_data' / 'conceptset.json'
    with open(path, encoding='utf-8') as stream:
        labels = json.load(stream)['conceptset_labels']
    return {int(value[0]) for value in labels.values()}


def _filename_checks(report, filename, glottolog_checker):
    if not filename:
        report.add('F001', 'Выберите CSV-файл.')
        return

    if not filename.endswith('.csv'):
        report.add('F002', 'Файл должен иметь расширение .csv.')

    stem = filename[:-4] if filename.endswith('.csv') else Path(filename).stem
    if ' ' in stem:
        report.add('F006', 'Замените пробелы в названии языка на нижние подчёркивания.')

    parts = stem.split('_', 1)
    if len(parts) != 2 or not parts[1]:
        report.add('F003', 'Назовите файл по шаблону glottocode_Language_Name.csv.')
    glottocode = parts[0]
    if not re.fullmatch(r'[a-z0-9]{8}', glottocode):
        report.add(
            'F004',
            'Glottocode должен состоять из 8 строчных латинских букв или цифр.',
            value=glottocode,
        )
        return

    result = glottolog_checker(glottocode)
    if isinstance(result, bool):
        result = GlottologResult(result)
    if result.exists is False:
        report.add('F005', f'Glottocode {glottocode} не найден на сайте Glottolog.')
    elif result.exists is None:
        report.add(
            'F010',
            'Не удалось проверить Glottocode на сайте Glottolog. Повторите попытку позже.',
            value=result.details,
        )


def _recognized_header(column):
    stripped = column.strip()
    if stripped in COLUMN_ALIASES:
        return COLUMN_ALIASES[stripped], False
    if stripped in REQUIRED_COLUMNS:
        return stripped, stripped != column
    compact = re.sub(r'\s+', '', stripped)
    if compact in ACTION_COLUMNS:
        return compact, False
    normalized = re.sub(r'\s*\.\s*', '.', stripped)
    normalized = COLUMN_ALIASES.get(normalized, normalized)
    if normalized in REQUIRED_COLUMNS:
        return normalized, True
    return column, False


def _header_checks(report, header):
    report.columns = len(header)
    normalized = []
    for column in header:
        if not column.strip():
            normalized.append(column)
            continue
        recognized, needs_fix = _recognized_header(column)
        normalized.append(recognized)
        if needs_fix:
            report.add(
                'C008',
                f'Исправьте название столбца «{column}» на «{recognized}».',
                column=column,
            )

    counts = defaultdict(int)
    for column in normalized:
        if column:
            counts[column] += 1
    for column, count in counts.items():
        if column and count > 1:
            report.add('C005', f'Столбец «{column}» указан несколько раз.', column=column)

    present = set(normalized)
    for column in REQUIRED_COLUMNS:
        if column not in present:
            report.add('C007', f'Добавьте обязательный столбец «{column}»', column=column)

    valid = (
        set(REQUIRED_COLUMNS) <= set(normalized)
        and all(count == 1 for count in counts.values())
    )
    return normalized, valid


def _parse_frame(report, value, row_number, concepticon_ids):
    parts = value.split(',')
    if any(not part.strip() for part in parts):
        report.add(
            'FR004',
            f'Строка {row_number}: удалите лишнюю запятую в «Фрейм».',
            row=row_number,
            column='Фрейм',
            value=value,
        )
        return None
    if any(not re.fullmatch(r'[1-9]\d*', part.strip()) for part in parts):
        code = 'FR005' if re.search(r'[A-Za-zА-Яа-я]', value) else 'FR001'
        message = (
            f'Строка {row_number}: в «Фрейм» найден текст вместо ID Concepticon. '
            'Удалите служебный комментарий.'
            if code == 'FR005'
            else f'Строка {row_number}: «{value}» не является списком ID Concepticon.'
        )
        report.add(code, message, row=row_number, column='Фрейм', value=value)
        return None

    ids = [int(part.strip()) for part in parts]
    for concept_id in sorted(set(ids)):
        if concept_id not in concepticon_ids:
            report.add(
                'FR002',
                f'Строка {row_number}: ID Concepticon {concept_id} не найден.',
                row=row_number,
                column='Фрейм',
                value=str(concept_id),
            )
    for concept_id in sorted({item for item in ids if ids.count(item) > 1}):
        report.add(
            'FR003',
            f'Строка {row_number}: ID Concepticon {concept_id} указан повторно.',
            row=row_number,
            column='Фрейм',
            value=str(concept_id),
        )
    return tuple(sorted(set(ids)))


def _has_control_characters(value):
    return any(unicodedata.category(char) == 'Cc' and char not in '\n\r\t' for char in value)


def _row_checks(report, rows, line_numbers, columns, concepticon_ids):
    records = []
    raw_seen = {}
    duplicate_keys = defaultdict(list)

    for values, row_number in zip(rows, line_numbers):
        if len(values) != len(columns):
            report.add(
                'R001',
                f'В строке {row_number} должно быть {len(columns)} полей, найдено {len(values)}. '
                'Проверьте запятые и кавычки.',
                row=row_number,
            )
            if len(values) < len(columns):
                values = values + [''] * (len(columns) - len(values))
            else:
                values = values[:len(columns)]

        record = {column: values[index] for index, column in enumerate(columns)}
        populated_core = sum(bool(record[column].strip()) for column in ('Значение', 'Фрейм', 'Форма', 'А-группа'))
        if populated_core < 3:
            report.add(
                'R002',
                f'Строка {row_number} не похожа на строку глагола. '
                'Удалите комментарий, легенду или служебный текст.',
                row=row_number,
            )

        for column in REQUIRED_VALUE_COLUMNS:
            if not record[column].strip():
                code = {
                    'Значение': 'R003',
                    'Фрейм': 'R004',
                    'Форма': 'R005',
                    'А-группа': 'R006',
                    'Источник': 'R007',
                }.get(column, 'R009')
                message = (
                    f'Строка {row_number}: заполните «{column}».'
                    if code != 'R009'
                    else f'Строка {row_number}, «{column}»: допустимы только 0 или 1.'
                )
                report.add(code, message, row=row_number, column=column)

        for column in ACTION_COLUMNS:
            value = record[column].strip()
            if value and value not in {'0', '1'}:
                report.add(
                    'R009',
                    f'Строка {row_number}, «{column}»: допустимы только 0 или 1.',
                    row=row_number,
                    column=column,
                    value=record[column],
                )

        for column, value in record.items():
            if _has_control_characters(value):
                report.add(
                    'D003',
                    f'Строка {row_number}, «{column}»: удалите недопустимый управляющий символ.',
                    row=row_number,
                    column=column,
                )

        frame = None
        if record['Фрейм'].strip():
            frame = _parse_frame(report, record['Фрейм'].strip(), row_number, concepticon_ids)

        group_parts = [part.strip() for part in record['А-группа'].split('/')]
        if record['А-группа'].strip() and any(not part for part in group_parts):
            report.add(
                'A003',
                f'Строка {row_number}: удалите лишний разделитель «/» в А-группе.',
                row=row_number,
                column='А-группа',
                value=record['А-группа'],
            )
        if len(group_parts) != len(set(group_parts)):
            report.add(
                'A004',
                f'Строка {row_number}: исправьте повтор или пустую форму в А-группе.',
                row=row_number,
                column='А-группа',
                value=record['А-группа'],
            )
        form = record['Форма'].strip()
        if form and record['А-группа'].strip() and form not in group_parts:
            report.add(
                'A001',
                f'Строка {row_number}: форма «{form}» отсутствует в А-группе «{record["А-группа"]}».',
                row=row_number,
                column='А-группа',
            )
            if len(group_parts) == 1:
                report.add(
                    'A002',
                    f'Строка {row_number}: для одиночной группы укажите «{form}».',
                    row=row_number,
                    column='А-группа',
                )

        raw_key = tuple(values)
        if raw_key in raw_seen:
            report.add(
                'D001',
                f'Строки {raw_seen[raw_key]} и {row_number} полностью совпадают.',
                row=row_number,
            )
        else:
            raw_seen[raw_key] = row_number

        if frame and form and record['Значение'].strip():
            duplicate_keys[(frame, form, record['Значение'].strip())].append(row_number)
        records.append((row_number, record, frame, tuple(group_parts)))

    for (frame, form, meaning), row_numbers in duplicate_keys.items():
        if len(row_numbers) > 1:
            report.add(
                'D002',
                f'Строки {", ".join(map(str, row_numbers))}: повторяется форма «{form}» '
                f'со значением «{meaning}» в одном фрейме.',
                row=row_numbers[0],
                column='Форма',
            )

    _action_group_checks(report, records)


def _action_group_checks(report, records):
    forms_by_frame = defaultdict(lambda: defaultdict(list))
    for row_number, record, frame, group_parts in records:
        if frame and record['Форма'].strip():
            forms_by_frame[frame][record['Форма'].strip()].append((row_number, group_parts))

    emitted = set()
    for row_number, record, frame, group_parts in records:
        if not frame or not record['А-группа'].strip() or any(not part for part in group_parts):
            continue
        for member in group_parts:
            member_rows = forms_by_frame[frame].get(member, [])
            if not member_rows:
                key = ('A005', frame, group_parts, member)
                if key not in emitted:
                    report.add(
                        'A005',
                        f'А-группа «{record["А-группа"]}»: отсутствует строка для формы «{member}».',
                        row=row_number,
                        column='А-группа',
                    )
                    emitted.add(key)
                continue
            for member_row, member_group in member_rows:
                if member_group != group_parts:
                    key = ('A006', frame, member, member_row, group_parts)
                    if key not in emitted:
                        report.add(
                            'A006',
                            f'Форма «{member}»: А-группа записана не так, как у остальных её членов.',
                            row=member_row,
                            column='А-группа',
                        )
                        emitted.add(key)


def validate_csv(
    filename: str,
    contents: bytes,
    *,
    concepticon_ids: set[int] | None = None,
    glottolog_checker: Callable[[str], GlottologResult | bool] = check_glottocode,
    max_file_size: int = MAX_FILE_SIZE,
):
    report = ValidationReport()
    _filename_checks(report, filename, glottolog_checker)

    if not contents:
        report.add('F007', 'Файл пуст.')
        report.sort()
        return report
    if len(contents) > max_file_size:
        report.add('F009', f'Файл превышает допустимый размер {max_file_size // 1024 // 1024} МБ.')
        report.sort()
        return report
    if contents.startswith(b'\xef\xbb\xbf'):
        report.add('F008', 'Сохраните файл в кодировке UTF-8 без BOM.')
        report.sort()
        return report
    try:
        text = contents.decode('utf-8')
    except UnicodeDecodeError:
        report.add('F008', 'Сохраните файл в кодировке UTF-8 без BOM.')
        report.sort()
        return report

    reader = csv.reader(io.StringIO(text, newline=''), delimiter=',', strict=True)
    parsed = []
    line_numbers = []
    try:
        for row in reader:
            parsed.append(row)
            line_numbers.append(reader.line_num)
    except csv.Error as error:
        report.add('C001', f'Не удалось прочитать CSV: {error}.')
        report.sort()
        return report

    if not parsed:
        report.add('F007', 'Файл пуст.')
        report.sort()
        return report
    if len(parsed[0]) == 1 and ';' in parsed[0][0]:
        report.add('C002', 'Используйте запятую в качестве разделителя CSV.')
        report.sort()
        return report

    candidate_rows = parsed[1:]
    while candidate_rows and (
        not candidate_rows[-1]
        or all(not value.strip() for value in candidate_rows[-1])
    ):
        candidate_rows.pop()
    report.data_rows = len(candidate_rows)

    header, header_valid = _header_checks(report, parsed[0])
    if not header_valid:
        report.sort()
        return report

    rows = parsed[1:]
    row_lines = line_numbers[1:]
    while rows and (not rows[-1] or all(not value.strip() for value in rows[-1])):
        rows.pop()
        row_lines.pop()
    if not rows:
        report.add('C009', 'В таблице нет строк с глаголами.')
        report.sort()
        return report

    report.data_rows = len(rows)
    _row_checks(
        report,
        rows,
        row_lines,
        header,
        concepticon_ids if concepticon_ids is not None else load_concepticon_ids(),
    )
    report.sort()
    return report
