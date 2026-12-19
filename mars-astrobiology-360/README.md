# Mars Astrobiology 360°

An interactive planetary research explorer built around a WebGL Mars globe, NASA/USGS global datasets and two locally integrated regional terrain models.

## Live experience

https://sanjayselvam-alt.github.io/sanju-mini-project-lab/mars-astrobiology-360/

Choose locations in the left catalogue to fly toward volcanoes, mountains, canyons, basins, dune fields, polar deposits, ancient lake environments and ice regions. Rotate, pan and zoom the globe; switch global and regional layers independently.

The research console includes Overview, Geology, Climate, Water & Ice, Minerals, Missions, Landscapes and Data Atlas. There are 15 selectable locations. Jezero and Gale/Curiosity now have local 3D terrain patches; other locations use global MOLA/Viking relief, selected NASA image references and links to specialist orbital viewers.

## Multi-resolution planetary data

- **Global elevation:** NASA MGS MOLA MEGDR at 16 pixels/degree, resampled into a 512 × 256 browser texture and globe mesh.
- **Global imagery:** NASA Ames / USGS Viking MDIM 2.1 colorized global mosaic, originally about 232 m/pixel at the equator, reduced to a 1,024 × 512 browser texture.
- **Jezero regional elevation:** USGS Mars 2020 CTX DEM, 20 m/pixel source. The project uses a 512 × 582 regional mesh/height texture and a reduced browse orthomosaic.
- **Jezero regional imagery:** USGS CTX orthomosaic, approximately 5 m/pixel source, resampled for browser display.
- **Gale regional elevation:** USGS MSL Gale Merged DEM 1 m product, assembled from HRSC, CTX and HiRISE stereo DEM sources tied to MOLA. The project extracts an approximately 8.2 km square around Curiosity/Bagnold and uses a 512 × 512 mesh at about 16 m sample spacing.
- **Gale regional imagery:** USGS MSL Gale Merged Orthophoto Mosaic 25 cm source. The app packages a matching 512 × 512 grayscale image chip, point-sampled to about 16 m spacing.

The source pixel sizes above describe the original products. They are not the final mesh or browser texture resolutions.

## Regional fly-to and ground-level views

Selecting Jezero switches the globe to the local CTX terrain patch. Selecting Gale Crater or Bagnold Dunes switches to the Gale/Curiosity regional 1 m DEM and orthophoto sample. The two regional layers have independent visibility controls. Global surface imagery can be switched separately.

The Bagnold location also opens a real Curiosity Navcam full-circle panorama as a horizontally draggable ground-level view. This is a single rover panorama, not continuous Mars Street View.

For wider orbital coverage, use the [Caltech Global CTX 5 m 3D SceneView](https://murray-lab.caltech.edu/CTX/V01/SceneView/), [NASA Mars Trek](https://trek.nasa.gov/marsbeta/), [NASA HiRISE](https://hirise.lpl.arizona.edu/) and [JMARS](https://jmars.mars.asu.edu/).

## Important scientific limits

- The global MOLA grid includes interpolated cells. Its original spacing is about 3.7 km/pixel at the equator; the browser mesh is much coarser.
- The Viking color mosaic is historical global imagery, not modern HiRISE or CTX coverage.
- The Jezero CTX DEM source is 20 m/pixel, but the web mesh is resampled over a broad regional footprint. It is not a 20 m-per-vertex mesh.
- The Gale source DEM has 1 m/pixel grid spacing, but the packaged 512 × 512 mesh samples it at about 16 m intervals over an ~8.2 km square. The underlying product combines stereo DEM sources and is controlled to MOLA; grid spacing is not a guarantee of uniform 1 m measurement accuracy.
- The Gale orthophoto source is 25 cm/pixel grayscale. The packaged 512 × 512 image is point-sampled at about 16 m intervals. It is not shown at native 25 cm/pixel resolution.
- A constant local anchor adjustment is used on each regional patch to soften its boundary against the global MOLA globe. This is a visualization alignment, not a formal vertical-datum conversion or scientific correction.
- Only Jezero and the Curiosity/Bagnold area have local mesh patches in this project. Other selected landmarks use global terrain and links to their specialist orbital products.
- Seasonal polar frost is often CO₂. The south polar residual cap is CO₂-rich while polar layered deposits also contain water ice. Brightness alone does not prove water ice.
- The three blue ice-candidate markers supplied earlier remain unverified placeholders.
- Habitability, organics, candidate biosignatures and confirmed life are distinct evidence categories. No Martian organism has been confirmed.

This is an educational visualization. Use original mission products, PDS labels, coordinate references and validated control for science, navigation or engineering work.

## Primary dataset sources

- NASA PDS Geosciences Node, MOLA MEGDR: https://pds-geosciences.wustl.edu/missions/mgs/megdr.html
- USGS Viking MDIM 2.1: https://astrogeology.usgs.gov/search/map/Mars/Viking/MDIM21/Mars_Viking_MDIM21_ClrMosaic_global_232m
- USGS Jezero CTX DEM and orthomosaic: https://astrogeology.usgs.gov/search/map/mars_2020_science_investigation_ctx_dem_mosaic
- USGS Gale 1 m MSL merged DEM: https://astrogeology.usgs.gov/search/map/mars_msl_gale_merged_dem_1m
- USGS Gale 25 cm MSL merged orthophoto: https://astrogeology.usgs.gov/search/map/mars_msl_gale_merged_orthophoto_mosaic_25cm
- NASA Curiosity Bagnold panorama PIA21268: https://science.nasa.gov/photojournal/full-circle-vista-with-a-linear-shaped-martian-sand-dune/

Image/data attribution remains with NASA/JPL-Caltech, USGS Astrogeology Science Center, ESA/DLR and the source mission providers as applicable.

## Firebase Hosting

This folder is configured for the separate Firebase Hosting site mars-astrobiology-360 in project sanju-projects-hub. It does not replace the project's default Hosting site.

From an authenticated Firebase CLI terminal:

    git clone https://github.com/sanjayselvam-alt/sanju-mini-project-lab.git
    cd sanju-mini-project-lab/mars-astrobiology-360
    firebase hosting:sites:create mars-astrobiology-360 --project sanju-projects-hub
    firebase target:apply hosting mars-360 mars-astrobiology-360 --project sanju-projects-hub
    firebase deploy --only hosting:mars-360 --project sanju-projects-hub

Skip hosting:sites:create if the site already exists.

## High-resolution close-up mode

The on-globe **Zoom In / Zoom Out** controls now scale from the active OrbitControls target, so they remain centred on a selected surface location instead of moving the camera through Mars. Scroll-wheel and touch-pinch zoom continue to use OrbitControls.

The **4K CTX detail** switch streams orbital image tiles around the currently selected location from the Caltech / NASA CTX global mosaic tile service. Desktop mode composes an 8 × 8 grid of 512 px tiles into a 4096 × 4096 texture; compact/mobile mode uses a 4 × 4 grid and a 2048 × 2048 texture. The app raises its WebGL render target to a maximum 4096-pixel edge while this mode is enabled. Tiles are requested only for the selected site, not for the entire planet.

The service is capped at zoom level 11 and serves 512 px tiles; its displayed ground sampling is approximately 10 m/pixel near the equator at the highest service level, although the underlying CTX mosaic source is described as 5 m/pixel. This is a grayscale, image-only context layer: it does not add new elevation measurements. The Beta01 global mosaic is uncontrolled, so image-to-terrain registration offsets and seams can remain. The MOLA globe and the local Jezero / Gale elevation meshes remain the elevation sources.

Tile service: https://astro.arcgis.com/arcgis/rest/services/OnMars/CTX/MapServer/tile/{z}/{row}/{col}
