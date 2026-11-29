from pathlib import Path

import streamlit as st

from validator import validate_csv

st.set_page_config(
    page_title='Проверка таблицы ADB',
    page_icon='✓',
    layout='wide',
    initial_sidebar_state='collapsed',
)

st.markdown(
    '''
    <style>
      .block-container {max-width: 1120px; padding-top: 2.5rem; padding-bottom: 4rem;}
      h1 {letter-spacing: -0.035em;}
      [data-testid="stFileUploader"] {border-radius: 14px;}
      [data-testid="stMetric"] {background: #f8f6f3; border: 1px solid #e5ded7; padding: 1rem; border-radius: 12px;}
      .intro {font-size: 1.12rem; color: #55504c; max-width: 760px;}
    </style>
    ''',
    unsafe_allow_html=True,
)

st.title('Проверка таблицы')
st.markdown(
    '<p class="intro">Проверьте свою таблицу перед её добавлением в <em>Акциональную базу данных</em></p>',
    unsafe_allow_html=True,
)

with st.expander('Как назвать таблицу', expanded=False):
    st.markdown(
        '''
        В качестве названия таблицы используйте сочетание Glottocode, который можно
        найти на странице языка в [Glottolog](https://glottolog.org/), и названия
        языка, которое вы ожидаете увидеть на сайте. Glottocode и название языка
        соединяются с помощью нижнего подчёркивания. Если название языка состоит из
        нескольких слов, они также соединяются с помощью нижнего подчёркивания.

        У языка может не быть отдельной страницы в Glottolog и Glottocode. В этом
        случае используйте Glottocode первого языка уровнем выше, у которого он
        есть.

        Например, для кильдинского саамского языка таблица должна называться
        `kild1236_Kildin_Saami.csv`.
        ''',
    )

with st.expander('Описание столбцов', expanded=False):
    st.markdown(
        '''
        **Значение** — русское значение глагола.

        Пример: `стоять`

        **Фрейм** — ID одного или нескольких фреймов из
        [Concepticon](https://concepticon.clld.org/), перечисленных через запятую.
        Фреймы можно искать на странице [Concept sets](https://concepticon.clld.org/parameters)
        по столбцам Name и Definition. В случае, если *глагольный* фрейм найти не
        удаётся, используйте ближайший *неглагольный* фрейм. Например, для `болеть`
        используется фрейм SICK 1847.

        Пример: `570, 1442`

        **Форма** — начальная форма глагола, записанная в орфографии языка.

        Пример: `čuenče`

        **А-группа** — название акциональной группы, в которую входит глагол,
        полученное объединением начальных форм всех глаголов, которые в неё входят.
        Если в акциональную группу входит один глагол, то значение в столбце
        **А-группа** совпадает со значением в столбце **Форма**. В противном случае
        начальные формы глаголов, входящих в акциональную группу, перечисляются через
        `/`. Значения в столбце **А-группа** должны совпадать у всех глаголов,
        входящих в одну акциональную группу.

        Пример: `čuenče / čuenčle`

        **перф.EP**, **перф.EMP**, **перф.ES**, **перф.Q**, **перф.P**,
        **перф.P2**, **перф.MP**, **перф.S**, **имперф.P**, **имперф.P2**,
        **имперф.MP**, **имперф.S** — наличие (`1`) или отсутствие (`0`) у глагола
        соответствующей интерпретации в перфективной или имперфективной форме.

        **Источник** — ссылка на источник информации об акциональных характеристиках
        глагола.

        Пример: `Кошелева, Рачинская, Егоров 2021`

        **Комментарии** — любые комментарии, которые вы желаете оставить. Этот
        столбец можно оставить полностью или частично пустым.
        ''',
    )

st.divider()
st.subheader('Загрузите таблицу')
uploaded_file = st.file_uploader(
    'Перетащите CSV-файл сюда или выберите его на компьютере',
    type=['csv'],
    accept_multiple_files=False,
    help='Максимальный размер — 10 МБ.',
)

if uploaded_file is not None:
    with st.spinner('Проверяем таблицу и Glottocode…'):
        report = validate_csv(uploaded_file.name, uploaded_file.getvalue())

    st.subheader('Результат')
    if report.is_ready:
        st.success('Таблица готова к загрузке', icon='✅')
    else:
        st.error('Таблица пока не готова к загрузке', icon='❌')

    rows_metric, errors_metric = st.columns(2)
    rows_metric.metric('Строк с глаголами', report.data_rows)
    errors_metric.metric('Ошибок', len(report.errors))

    if report.issues:
        st.dataframe(
            [issue.as_dict() for issue in report.issues[:100]],
            width='stretch',
            hide_index=True,
        )
        if len(report.issues) > 100:
            st.caption(f'Показаны первые 100 проблем из {len(report.issues)}.')
        st.download_button(
            'Скачать отчёт',
            report.to_csv(),
            file_name=f'{Path(uploaded_file.name).stem}_validation_report.csv',
            mime='text/csv',
        )
