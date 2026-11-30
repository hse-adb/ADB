from types import SimpleNamespace

import pytest
import transaction
from clld.db.meta import DBSession
from pycldf import Dataset
from pyramid import paster

from ADB import models
from ADB.scripts import initializedb


@pytest.fixture(scope='session')
def data(db):
    args = SimpleNamespace(
        cldf=Dataset.from_metadata('ADB/data/metadata.json'),
    )
    with transaction.manager:
        initializedb.main(args)
    yield db


@pytest.fixture
def env(data, pytestconfig):
    environment = paster.bootstrap(pytestconfig.getoption('appini'))
    DBSession.configure(bind=data, expire_on_commit=False)
    environment['request'].translate = lambda text, **kw: text
    return environment
