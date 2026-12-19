# Mars 360° — Science datasets and resolution record

## 1. Global elevation: NASA MGS MOLA MEGDR

**Product:** MOLA Mission Experiment Gridded Data Record, 16 pixels/degree global product MEGT90N000EB.

- NASA PDS Geosciences Node: https://pds-geosciences.wustl.edu/missions/mgs/megdr.html
- PDS4 product label: https://pds-geosciences.wustl.edu/mgs/urn-nasa-pds-mgs_mola_topography_derived/meg016/megt90n000eb.xml
- Global elevation raster: https://pds-geosciences.wustl.edu/mgs/urn-nasa-pds-mgs_mola_topography_derived/meg016/megt90n000eb.img

The label defines a 5,760-sample by 2,880-line equirectangular grid, planetocentric latitude, positive-east longitude, and signed big-endian 16-bit elevations in metres. MOLA topography is expressed relative to the MOLA areoid. The product range is approximately −8,177 m to +21,171 m; some cells without direct observations are interpolated.

App processing: the global grid is resampled to a 512 × 256 texture and sphere mesh. The compact global height texture uses a 12-bit encoding with about 7.17 m per storage step; that is encoding quantization, not the accuracy of the original altimetry. The global mesh has roughly 42 km between equatorial vertices, so it is a planetary overview rather than rover-scale terrain.

## 2. Global colour imagery: NASA Ames / USGS Viking MDIM 2.1

**Product:** Viking MDIM 2.1 Colorized Global Mosaic.

Source: https://astrogeology.usgs.gov/search/map/Mars/Viking/MDIM21/Mars_Viking_MDIM21_ClrMosaic_global_232m

The original mosaic is approximately 231–232 m/pixel at the equator. The website uses a reduced 1,024 × 512 texture for performance. It is a historical global colour base, not the native-resolution image and not modern CTX or HiRISE coverage.

## 3. Jezero regional topography: USGS Mars 2020 CTX DEM

**Product:** M20 Jezero Crater CTX DEM, 20 m/pixel source.

- USGS product page: https://astrogeology.usgs.gov/search/map/mars_2020_science_investigation_ctx_dem_mosaic
- PDS4 label: https://astrogeology.usgs.gov/ckan/dataset/f8ef46b8-d512-4c46-b825-fe9633c38e1c/resource/5691ea08-1db4-4018-a341-e415e716add7/download/m20_jezerocrater_ctxdem_20m.xml
- Original GeoTIFF: https://planetarymaps.usgs.gov/mosaic/mars2020_trn/CTX/ScienceInvestigationMaps_JPL/M20_JezeroCrater_CTXDEM_20m.tif

The PDS label defines 4,456 samples by 5,067 lines, 20 m/pixel resolution, planetocentric coordinates, positive-east longitude, equirectangular projection and standard parallel 18.4663°. The footprint is approximately 76.9974°E to 78.5826°E and 17.5805°N to 19.2902°N. Elevations are in metres; the cartography metadata does not explicitly identify a separate vertical datum.

App processing: the real CTX DEM was resampled into a 512 × 582 regional height texture and matching mesh. The display texture uses 8-bit grayscale encoding. The mesh spans a broad crater-scale footprint and is not a 20 m-per-vertex reconstruction. A reduced browse image from the matched ~5 m/pixel CTX orthomosaic is used for surface texture.

The Jezero display patch is locally offset to match the global MOLA height at one anchor coordinate to soften the mesh boundary. This is a visualization alignment, not a formal conversion of the CTX data to the MOLA areoid datum. The source GeoTIFF is unchanged.

## 4. Gale regional topography: USGS MSL Gale Merged DEM 1 m

**Product:** Mars MSL Gale Merged DEM, version 3 (MSL_Gale_DEM_Mosaic_1m_v3).

- USGS Astrogeology product page: https://astrogeology.usgs.gov/search/map/mars_msl_gale_merged_dem_1m
- Original GeoTIFF: https://planetarymaps.usgs.gov/mosaic/Mars/MSL/MSL_Gale_DEM_Mosaic_1m_v3.tif

The USGS product is a mosaic built from High Resolution Stereo Camera (HRSC), Mars Reconnaissance Orbiter Context Camera (CTX) and HiRISE stereo DEMs. The sources are georeferenced through HRSC / CTX / HiRISE registration and tied to a MOLA control base. The catalogue reports 1 m/pixel product spacing and elevation values in metres; it also notes that where HiRISE stereo coverage is absent, CTX, HRSC and ultimately lower-resolution MOLA data can contribute. Therefore, a 1 m grid spacing does not mean every cell comes from an independent 1 m-resolution observation.

The global catalogue product dimensions are 32,980 samples × 57,440 lines and its Gale footprint is approximately 137.1242°E to 137.6806°E and 4.1296°S to 5.0987°S. The product page reports elevations from about −4,625.875 m to −322.56 m and states that the vertical/horizontal quality follows the control network.

**App subset:** The application extracts an approximately 8.2 km × 8.2 km window centred near 4.6°S, 137.4°E, in the Curiosity / Bagnold dune part of Gale. The source DEM is sampled every 16 m into a 512 × 512 12-bit height texture and a matching local mesh. The mesh has about 16 m sample spacing; it is not a 1 m-per-vertex rendering. The compact height encoding covers the published product range, so its numerical quantization is about one metre per code step. That is not the same as one-metre absolute elevation accuracy.

For visual continuity only, the local patch receives a constant offset so its selected anchor sample matches the global MOLA surface at that point. This is a local display alignment, not a formal datum transformation. The regional source product is already controlled to MOLA.

## 5. Gale regional imagery: USGS MSL Gale Merged Orthophoto Mosaic 25 cm

**Product:** Mars MSL Gale Merged Orthophoto Mosaic 25 cm, version 3.

- USGS Astrogeology product page: https://astrogeology.usgs.gov/search/map/mars_msl_gale_merged_orthophoto_mosaic_25cm
- Original mosaic: https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/MSL_Gale_Orthophoto_Mosaic_25cm_v3.tif

The USGS catalogue describes a grayscale product built from HRSC orthophotos, CTX map-projected imagery and HiRISE orthophotos registered to the MOLA base through HRSC. The source grid spacing is 25 cm/pixel. The image is single-band grayscale.

**App subset:** A geographically matched 512 × 512 chip was extracted over the same ~8.2 km square as the Gale DEM tile. Its source rows and columns are sampled every 64 pixels (0.25 m × 64 = about 16 m between displayed samples). The browser texture is therefore a reduced overview, not native 25 cm/pixel imagery. It is aligned to the DEM footprint.

## 6. Bagnold ground panorama

**Product:** Curiosity Navcam full-circle panorama PIA21268.

- NASA Photojournal page: https://science.nasa.gov/photojournal/full-circle-vista-with-a-linear-shaped-martian-sand-dune/

The Bagnold location opens this rover panorama in a horizontally draggable viewer. It is a real rover camera mosaic, but only at that specific rover site; Mars has no continuous planet-wide ground-level Street View network.

## 7. Other regional and global high-resolution viewers

- Caltech Global CTX 5 m SceneView: https://murray-lab.caltech.edu/CTX/V01/SceneView/
- NASA Mars Trek: https://trek.nasa.gov/marsbeta/
- NASA HiRISE catalogue: https://hirise.lpl.arizona.edu/
- JMARS planetary GIS: https://jmars.mars.asu.edu/

The current local mesh tiles cover Jezero and the Curiosity/Bagnold subregion of Gale. Olympus Mons, Tharsis Montes, Valles Marineris, Hellas, Nili Patera and polar regions still use global terrain with curated imagery and links to their high-resolution orbital products.

## 8. Scientific interpretation and cautions

- Gale is a 154 km impact crater with the layered mound Aeolis Mons (Mount Sharp) rising about 5.5 km above the crater floor. Curiosity studies sedimentary deposits, ancient lake environments, minerals and organic chemistry there.
- Curiosity landed in Gale in August 2012. The rover's work at Yellowknife Bay identified an ancient lake environment with conditions favourable for microbial habitability; that is not evidence that life was present.
- Bagnold is a wind-built dune field. NASA Curiosity imagery provides ground-level context for dune morphology and sediment.
- North polar layered deposits are water-ice-rich with dust layers; seasonal surface frost is commonly CO₂.
- The south polar region contains water-ice deposits and a residual CO₂-rich cap. Brightness alone is not sufficient to identify water ice.
- Phoenix observed shallow subsurface ice at Utopia Planitia.
- The three blue candidate ice markers in the project are user-provided placeholders and are not confirmed detections.
- Habitability, organic molecules, candidate biosignatures and confirmed life are separate evidence categories. No Martian organism has been confirmed.

Use original mission products, their PDS labels and validated control for science, navigation or engineering. This website is an educational visualization.

## 9. On-demand high-resolution CTX image tiles

The optional **4K CTX detail** layer streams the Caltech / NASA global Context Camera mosaic using the ArcGIS tile service:

`https://astro.arcgis.com/arcgis/rest/services/OnMars/CTX/MapServer/tile/{z}/{row}/{col}`

- Tile size: 512 × 512 px; service zoom levels 0–11.
- Desktop detail patch: 8 × 8 tiles, composited into a 4096 × 4096 CanvasTexture.
- Compact/mobile detail patch: 4 × 4 tiles, composited into a 2048 × 2048 CanvasTexture.
- At the highest service level, the tile grid corresponds to approximately 10 m/pixel near the equator; the underlying CTX mosaic source is 5 m/pixel.
- Only tiles surrounding the selected location are requested. The complete global mosaic is not downloaded.
- This is an image-only grayscale orbital layer. It does not create or replace elevation data. Jezero / Gale regional DEMs and global MOLA remain the elevation sources.
- The Beta01 global mosaic is uncontrolled: image-to-terrain offsets and mosaic seams are possible. Do not use the overlay for precision navigation or measurements.
- CORS image requests require `https://astro.arcgis.com` in the page's `img-src` Content Security Policy.

The wider Caltech Global CTX Mosaic (V01) is described as a 5 m/pixel, 5.7 terapixel dataset covering 99.5% of Mars between 88°S and 88°N. See https://murray-lab.caltech.edu/CTX/ for dataset provenance and access options.
