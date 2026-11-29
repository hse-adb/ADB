REQUIRED_COLUMNS = [
    'Значение',
    'Фрейм',
    'Форма',
    'А-группа',
    'перф.EP',
    'перф.EMP',
    'перф.ES',
    'перф.Q',
    'перф.P',
    'перф.P2',
    'перф.MP',
    'перф.S',
    'имперф.P',
    'имперф.P2',
    'имперф.MP',
    'имперф.S',
    'Источник',
    'Комментарии',
]

ACTION_COLUMNS = REQUIRED_COLUMNS[4:16]
REQUIRED_VALUE_COLUMNS = REQUIRED_COLUMNS[:-1]
COLUMN_ALIASES = {'A-группа': 'А-группа'}
MAX_FILE_SIZE = 10 * 1024 * 1024

