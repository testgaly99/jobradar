from scraper.ats import ashby, eightfold, greenhouse, lever, liste, personio, phenom, recruitee, sitemap

ADAPTER = {"greenhouse": greenhouse.hole_stellen, "ashby": ashby.hole_stellen, "personio": personio.hole_stellen,
           "recruitee": recruitee.hole_stellen, "sitemap": sitemap.hole_stellen, "liste": liste.hole_stellen,
           "phenom": phenom.hole_stellen, "eightfold": eightfold.hole_stellen,
           "lever": lever.hole_stellen}
