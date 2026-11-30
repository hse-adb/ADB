"""Maps of the application.

The map of the languages overview is the only one CLLD builds from a
URL by default (see ``clld.web.maps.Map.get_layers``), so the browser
has to request the GeoJSON separately. That request cannot work for the
static site, whose pages must be self-contained: the URL points at the
server the pages were rendered by, not at the published site.

With ``?static=1`` -- the mode the static site is built in, see
``scripts/build_static.py`` -- the layers are therefore embedded in the
page, exactly as ``SelectedLanguagesMap`` does for the frame maps.
"""
from clld.db.meta import DBSession
from clld.web.maps import Map, SelectedLanguagesMap

from ADB import models


class StaticLanguagesMap(Map):
    """The languages overview map, with its data inlined for a static site."""

    def get_layers(self):
        if self.req.params.get('static') != '1':
            return super().get_layers()

        languages = (
            DBSession.query(models.Variety)
            .filter(models.Variety.active == True)  # noqa: E712
            .order_by(models.Variety.pk)
            .all()
        )

        # SelectedLanguagesMap keeps the languages to map in an
        # attribute set up by its constructor.
        return SelectedLanguagesMap.get_layers(SelectedLanguagesMap(
            self.ctx,
            self.req,
            languages,
            eid=self.eid,
        ))
