import shutil
from pathlib import Path

import pytest
from selenium.webdriver.common.by import By


def has_firefox():
    return any([
        shutil.which('firefox'),
        shutil.which('geckodriver'),
        Path('/Applications/Firefox.app').exists(),
    ])


pytestmark = pytest.mark.skipif(
    not has_firefox(),
    reason='Firefox or geckodriver is required for Selenium smoke tests',
)


def test_ui(selenium):
    for path in ['/', '/languages', '/sources']:
        selenium.browser.get(selenium.url(path))
        assert selenium.browser.find_element(By.TAG_NAME, 'body')
