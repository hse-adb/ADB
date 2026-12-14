import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from ADB.add_data import add_table


PROJECT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_DIR / 'ADB' / 'data'
TABLES_DIR = PROJECT_DIR / 'ADB' / 'add_data' / 'tables'
CACHE_DIR = PROJECT_DIR / 'ADB' / 'add_data' / 'glottolog_cache'
DATABASE = PROJECT_DIR / 'db.sqlite'
CONFIG = PROJECT_DIR / 'development.ini'
GENERATED_FILES = (
    'languages.csv', 'frames.csv', 'frames_concepticon.csv', 'groups.csv',
    'lexemes.csv', 'lexeme_meaning.csv', 'examples.csv',
    'lexeme_meaning_example.csv',
)
# EMPTY_HEADERS = {
#     'frames.csv': ['frame_id', 'frame'],
#     'frames_concepticon.csv': ['frame_id', 'concepticon_id', 'concepticon'],
#     'groups.csv': ['group_id', 'language_id', 'frame_id', 'term'],
#     'lexemes.csv': ['lexeme_id', 'group_id', 'lexeme', 'russian'],
#     'lexeme_meaning.csv': ['lexeme_id', 'meaning_id'],
#     'examples.csv': [
#         'example_id', 'language_id', 'primary_text', 'analyzed_word', 'gloss',
#         'translated_text', 'meta_language_id', 'lgr_conformance',
#         'grammaticality_judgement',
#     ],
#     'lexeme_meaning_example.csv': [
#         'lexeme_id', 'meaning_id', 'example_id', 'position',
#     ],
# }


def write_csv(path, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        csv.writer(stream).writerows(rows)


def cached_language_row(table, language_id):
    code = add_table.table_glottocode(table)
    for existing in add_table.read_language_rows():
        if existing.get('Glottocode') == code:
            existing['language_id'] = str(language_id)
            return [existing.get(column, '') for column in add_table.LANGUAGE_COLUMNS]
    cache_path = CACHE_DIR / f'{code}.json'
    links_path = CACHE_DIR / f'{code}.links.json'
    if cache_path.exists():
        data = json.loads(cache_path.read_text(encoding='utf-8'))
        links = json.loads(links_path.read_text(encoding='utf-8')) if links_path.exists() else {}
        coordinates = add_table.direct_glottolog_coordinates(data)
        row = add_table.language_row_from_glottolog(
            data,
            language_id,
            coordinates=coordinates,
            glottolog_links=links.get('glottolog_links', []),
            wals_info=links.get('wals_info', {}),
        )
    else:
        data = add_table.fetch_glottolog_languoid(code)
        links = add_table.fetch_glottolog_links(code)
        coordinates = add_table.resolve_glottolog_coordinates(data)
        row = add_table.language_row_from_glottolog(
            data,
            language_id,
            coordinates=coordinates,
            glottolog_links=links,
            wals_info=add_table.resolve_wals_language_info(data, links),
        )
    suffix = Path(table).stem[9:].replace('_', ' ').strip()
    if suffix:
        row[1] = suffix
    return row


def prepare_empty_data(destination, tables):
    destination.mkdir()
    shutil.copy2(DATA_DIR / 'metadata.json', destination / 'metadata.json')
    shutil.copy2(DATA_DIR / 'meanings.csv', destination / 'meanings.csv')
    for filename, header in add_table.COLUMN_NAMES.items():
        if filename == "languages": continue
        write_csv(destination / (filename + ".csv"), [header])
    rows = [add_table.LANGUAGE_COLUMNS]
    added_codes = set()
    for table in tables:
        code = add_table.table_glottocode(table)
        if code in added_codes:
            continue
        try:
            rows.append(cached_language_row(table, len(rows)))
            added_codes.add(code)
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as error:
            raise RuntimeError(f'Не удалось подготовить язык {code}: {error}') from error
    write_csv(destination / 'languages.csv', rows)


def populate_data(destination, tables):
    imported = 0
    internal_to_global_ids = {}
    original_data_dir = add_table.DATA_DIR
    try:
        add_table.DATA_DIR = destination
        language_ids, duplicates = add_table.load_language_ids()
        for table in tables:
            try:
                language_id = add_table.get_table_language_id(
                    table, language_ids, duplicates,
                )
                state = add_table.add_language(str(table), language_id)
                if state is None:
                    raise RuntimeError(f'Не удалось импортировать {Path(table).name}')
                internal_to_global_ids[language_id] = state['internal_to_global_id']
                imported += 1
            except (OSError, ValueError, KeyError, IndexError) as error:
                raise RuntimeError(f'Не удалось импортировать {Path(table).name}: {error}') from error
        examples = []
        for table in sorted(add_table.EXAMPLE_TABLES_DIR.glob('*.csv')):
            language_id = add_table.get_table_language_id(table, language_ids, duplicates)
            examples.extend(add_table.add_examples(
                str(table), language_id, internal_to_global_ids[language_id],
            ) or [])
        add_table.write_examples(examples)
    finally:
        add_table.DATA_DIR = original_data_dir
    return imported


def rebuild_database():
    command = shutil.which('clld')
    if not command:
        raise RuntimeError('Команда clld не найдена. Сначала установите зависимости.')
    subprocess.run([
        command, 'initdb', '--cldf', str(DATA_DIR / 'metadata.json'), str(CONFIG),
    ], cwd=PROJECT_DIR, check=True)


def install(staged_data, table_to_copy=None):
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
    backup = PROJECT_DIR / 'backups' / f'before-update-{stamp}'
    backup.mkdir(parents=True)
    for filename in GENERATED_FILES:
        source = DATA_DIR / filename
        if source.exists():
            shutil.copy2(source, backup / filename)
    if DATABASE.exists():
        shutil.copy2(DATABASE, backup / DATABASE.name)

    copied_table = None
    saved_table = None
    try:
        for filename in GENERATED_FILES:
            shutil.copy2(staged_data / filename, DATA_DIR / filename)
        if table_to_copy is not None:
            copied_table = TABLES_DIR / table_to_copy.name
            if copied_table.exists():
                saved_table = backup / f'table-{copied_table.name}'
                shutil.copy2(copied_table, saved_table)
            if table_to_copy != copied_table.resolve():
                shutil.copy2(table_to_copy, copied_table)
        if DATABASE.exists():
            DATABASE.unlink()
        rebuild_database()
    except Exception:
        for filename in GENERATED_FILES:
            saved = backup / filename
            if saved.exists():
                shutil.copy2(saved, DATA_DIR / filename)
        saved_database = backup / DATABASE.name
        if DATABASE.exists():
            DATABASE.unlink()
        if saved_database.exists():
            shutil.copy2(saved_database, DATABASE)
        if copied_table is not None:
            if saved_table is not None:
                shutil.copy2(saved_table, copied_table)
            elif copied_table.exists():
                copied_table.unlink()
        raise
    print(f'Готово. Резервная копия: {backup}')


def add_one(table):
    table = table.resolve()
    with tempfile.TemporaryDirectory(prefix='adb-add-') as temporary:
        staged = Path(temporary) / 'data'
        shutil.copytree(DATA_DIR, staged)
        original_data_dir = add_table.DATA_DIR
        try:
            add_table.DATA_DIR = staged
            code = add_table.table_glottocode(table)
            if not code:
                raise RuntimeError('Имя файла должно начинаться с Glottocode')
            rows = add_table.read_language_rows()
            existing_codes = {
                (row.get('Glottocode') or '').strip() for row in rows
            }
            if code not in existing_codes:
                with (staged / 'languages.csv').open(
                    'a', encoding='utf-8', newline='',
                ) as stream:
                    csv.writer(stream).writerow(
                        cached_language_row(table, len(rows) + 1),
                    )
            language_ids, duplicates = add_table.load_language_ids()
            language_id = add_table.get_table_language_id(
                table, language_ids, duplicates,
            )
            if add_table.add_language(str(table), language_id) is None:
                raise RuntimeError(f'Не удалось добавить {table.name}')
        finally:
            add_table.DATA_DIR = original_data_dir
        install(staged, table)


def rebuild_all():
    tables = sorted(
        path for path in TABLES_DIR.glob('*.csv')
        if add_table.table_glottocode(path)
    )
    if not tables:
        raise RuntimeError(f'В {TABLES_DIR} нет таблиц с корректными именами')
    ignored = sorted(
        path.name for path in TABLES_DIR.glob('*.csv')
        if not add_table.table_glottocode(path)
    )
    if ignored:
        print('Не используются файлы без Glottocode в начале имени: ' + ', '.join(ignored))
    with tempfile.TemporaryDirectory(prefix='adb-rebuild-') as temporary:
        staged = Path(temporary) / 'data'
        prepare_empty_data(staged, tables)
        imported = populate_data(staged, tables)
        if not imported:
            raise RuntimeError('Не удалось добавить ни одной таблицы')
        install(staged)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Обслуживание базы данных ADB')
    commands = parser.add_subparsers(dest='command', required=True)
    add_parser = commands.add_parser('add', help='добавить одну новую таблицу')
    add_parser.add_argument('table', type=Path)
    commands.add_parser('rebuild', help='пересобрать всё из ADB/add_data/tables')
    args = parser.parse_args(argv)
    try:
        if args.command == 'add':
            add_one(args.table)
        else:
            rebuild_all()
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print(f'\nОПЕРАЦИЯ НЕ ВЫПОЛНЕНА: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
