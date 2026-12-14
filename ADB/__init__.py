from functools import partial

from pyramid.config import Configurator
from clld.interfaces import IMapMarker
from clld.web.app import ctx_factory
from clld.web.icon import MapMarker
from clld.web.views import resource_view

# we must make sure custom models are known at database initialization!
from ADB import models
from ADB import interfaces
from ADB.maps import StaticLanguagesMap


def main(global_config, **settings):
    config = Configurator(settings=settings)
    config.include('clld.web.app')
    config.include('ADB.datatables')
    config.add_route('methodology', '/methodology/')
    config.add_view(
        lambda request: {},
        route_name='methodology',
        renderer='methodology.mako',
    )
    config.add_route('methodology_no_slash', '/methodology')
    config.add_view(
        lambda request: {},
        route_name='methodology_no_slash',
        renderer='methodology.mako',
    )

    # Inlined map data, so that the pages built for the static site do
    # not depend on the server that rendered them.
    config.register_map('languages', StaticLanguagesMap)

    config.register_resource('frame', models.Frame, interfaces.IFrame, with_index=True)
    config.register_resource('group', models.Group, interfaces.IGroup, with_index=True)
    
    config.add_route_and_view(
        'frame_language',
        r'/frames/{id:[^/\.]+}/language/{language:[^/\.]+}',
        resource_view,
        factory=partial(ctx_factory, models.Frame, 'rsc'),
    )

    config.registry.registerUtility(MapMarker(), IMapMarker)

    return config.make_wsgi_app()
