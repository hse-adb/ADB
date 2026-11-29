import json
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


GLOTTOLOG_URL = 'https://glottolog.org/resource/languoid/id/{}.json'


@dataclass(frozen=True)
class GlottologResult:
    exists: bool | None
    details: str = ''


def check_glottocode(glottocode: str, opener=None) -> GlottologResult:
    opener = opener or urlopen
    request = Request(
        GLOTTOLOG_URL.format(glottocode),
        headers={'Accept': 'application/json', 'User-Agent': 'ADB-CSV-validator/1.0'},
    )
    try:
        response = opener(request, timeout=15)
        payload = json.loads(response.read().decode('utf-8'))
    except HTTPError as error:
        if error.code == 404:
            return GlottologResult(False)
        return GlottologResult(None, f'HTTP {error.code}')
    except (URLError, TimeoutError, OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        return GlottologResult(None, str(error))

    return GlottologResult(payload.get('id') == glottocode)

