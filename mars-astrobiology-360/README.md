# Mars Astrobiology 360°

An interactive planetary research explorer built around a WebGL Mars globe, NASA/USGS global datasets, and a higher-detail regional terrain model for Jezero Crater.

## Live experience

https://sanjayselvam-alt.github.io/sanju-mini-project-lab/mars-astrobiology-360/

Choose locations in the left catalogue to fly toward mountains, volcanic provinces, canyons, impact basins, dune fields, polar deposits and ice regions. Rotate, pan and zoom the globe; switch global terrain, regional CTX terrain, surface imagery and marker layers.

The research console includes Overview, Geology, Climate, Water & Ice, Minerals, Missions, Landscapes and Data Atlas. There are 15 selectable locations. Jezero is the first locally packaged regional 3D terrain patch. Other locations show the global MOLA/Viking surface plus NASA image references and links to specialist orbital viewers.

## Multi-resolution planetary data

- Global elevation: NASA MGS MOLA MEGDR at 16 pixels/degree, resampled into a compact 512 × 256 browser texture and mesh.
- Global imagery: NASA Ames / USGS Viking MDIM 2.1 colourized mosaic, originally about 232 m/pixel at the equator, reduced to a 1024 × 512 browser texture.
- Jezero regional elevation: USGS Mars 2020 CTX DEM with a 20 m/pixel source, resampled to a 512 × 582 browser height texture and mesh.
- Jezero regional imagery: USGS CTX orthomosaic with an approximately 5 m/pixel source, shown as a reduced browse image.
- Selected NASA orbital reference imagery for Olympus Mons, Nili Patera, north and south polar terrain, plus a Curiosity Bagnold dunes panorama.

## In-depth ground and orbital views

At selected sites, use the source links to open higher-resolution orbital products. The public Caltech Global CTX scene viewer and NASA Mars Trek provide broader map coverage than the local demonstration. The Bagnold site also opens a real Curiosity Navcam full-circle panorama as a horizontally draggable ground-level view.

Mars does not have continuous ground-level Street View coverage like Earth. Ground panoramas exist only at particular rover landing sites. The in-project high-resolution 3D terrain patch currently covers Jezero; other locations use global terrain and linked mission imagery.

## Important scientific limits

- The global MOLA grid includes interpolated cells; its original spacing is about 3.7 km at the equator and the display mesh is much coarser.
- The Viking colour mosaic is historical global imagery and is not modern HiRISE or CTX resolution.
- The Jezero CTX source DEM is 20 m/pixel, but the web mesh is resampled to 512 × 582 vertices and uses an 8-bit compact height texture.
- The Jezero CTX PDS label gives elevations in metres but does not explicitly identify a separate vertical datum. For visual continuity, the displayed local patch is offset to match the global MOLA value at one Jezero anchor point. This is not a formal vertical datum conversion.
- Other locations currently use global MOLA/Viking terrain and external higher-resolution viewers; they are not all equipped with local 3D mesh tiles in this project.
- Seasonal polar frost is often CO₂. The south polar residual cap is CO₂-rich while the layered deposits also contain water ice. Brightness alone does not prove water ice.
- The three blue candidate ice markers supplied earlier remain unverified placeholders.
- Habitability, organic molecules, candidate biosignatures and confirmed life are distinct evidence categories. No Martian organism has been confirmed.

This is an educational visualization. Use the original mission products and their metadata for science, navigation or engineering analysis.

## High-resolution public viewers

- Caltech Global CTX 5 m 3D SceneView: https://murray-lab.caltech.edu/CTX/V01/SceneView/
- NASA Mars Trek: https://trek.nasa.gov/marsbeta/
- NASA HiRISE image catalogue: https://hirise.lpl.arizona.edu/
- JMARS planetary GIS: https://jmars.mars.asu.edu/

## Data attribution

- NASA PDS Geosciences Node, MOLA MEGDR: https://pds-geosciences.wustl.edu/missions/mgs/megdr.html
- USGS Astrogeology, Viking MDIM 2.1: https://astrogeology.usgs.gov/search/map/Mars/Viking/MDIM21/Mars_Viking_MDIM21_ClrMosaic_global_232m
- USGS Jezero CTX DEM and orthomosaic: https://astrogeology.usgs.gov/search/map/mars_2020_science_investigation_ctx_dem_mosaic
- NASA Curiosity Bagnold dunes panorama PIA21268: https://science.nasa.gov/photojournal/full-circle-vista-with-a-linear-shaped-martian-sand-dune/

## Firebase Hosting

This folder is configured for the separate Firebase Hosting site mars-astrobiology-360 in project sanju-projects-hub. It does not replace the default Hosting site.

From an authenticated Firebase CLI terminal:

    git clone https://github.com/sanjayselvam-alt/sanju-mini-project-lab.git
    cd sanju-mini-project-lab/mars-astrobiology-360
    firebase hosting:sites:create mars-astrobiology-360 --project sanju-projects-hub
    firebase target:apply hosting mars-360 mars-astrobiology-360 --project sanju-projects-hub
    firebase deploy --only hosting:mars-360 --project sanju-projects-hub

Skip the hosting:sites:create command if the site already exists.