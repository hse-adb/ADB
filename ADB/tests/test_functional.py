def test_home(app):
    app.get_html('/', status=200)


def test_frame_detail_keeps_language_groups_separate(app):
    res = app.get('/frames/46', status=200)

    assert '&lt;ES S, S&gt;' not in res.text
    assert '&lt;ES, &mdash;&gt;<br>&lt;S, S&gt;' in res.text


def test_language_detail_shows_external_links(app):
    res = app.get('/languages/1', status=200)

    assert 'language-identifier-badges' in res.text
    assert 'language-wals-breadcrumb' in res.text
    assert 'Family:' in res.text
    assert 'Northwest Caucasian' in res.text
    assert 'Glottocode:' in res.text
    assert 'http://glottolog.org/resource/languoid/id/adyg1241' in res.text
    assert 'ISO 639-3:' in res.text
    assert 'https://iso639-3.sil.org/code/ady' in res.text
    assert 'language-links-panel' in res.text
    assert 'Adyghe (Abzakh) at WALS' in res.text
    assert 'https://en.wikipedia.org/wiki/Adyghe_language' in res.text
    assert 'https://phoible.org/languages/adyg1241' in res.text
    assert 'Spoken in:' in res.text
    assert 'https://wals.info/country/RU' in res.text
    assert 'Special:Search' not in res.text
    assert 'language-search-list' not in res.text
