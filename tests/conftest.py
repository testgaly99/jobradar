import pytest

from scraper.ats import sitemap


@pytest.fixture(autouse=True)
def _sitemap_zwischenspeicher_leeren():
    """Der Sitemap-Zwischenspeicher gilt je Prozess; Tests dürfen ihn nicht teilen."""
    sitemap._ZWISCHENSPEICHER.clear()
    yield
    sitemap._ZWISCHENSPEICHER.clear()
