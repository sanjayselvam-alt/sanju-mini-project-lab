# Mars 360° — Science datasets and resolution record

## 1. Global elevation: NASA MGS MOLA MEGDR

**Product:** MOLA Mission Experiment Gridded Data Record, 16 pixels/degree global product MEGT90N000EB.

- NASA PDS Geosciences Node: https://pds-geosciences.wustl.edu/missions/mgs/megdr.html
- PDS4 product label: https://pds-geosciences.wustl.edu/mgs/urn-nasa-pds-mgs_mola_topography_derived/meg016/megt90n000eb.xml
- Global elevation raster: https://pds-geosciences.wustl.edu/mgs/urn-nasa-pds-mgs_mola_topography_derived/meg016/megt90n000eb.img

The label defines a 5,760-sample by 2,880-line equirectangular grid, planetocentric latitude, positive-east longitude, and signed big-endian 16-bit elevations in metres. MOLA topography is expressed relative to the MOLA areoid. The source range is approximately −8,177 m to +21,171 m; some cells without direct observations are interpolated.

App processing: the global grid is resampled to a 512 × 256 texture and sphere mesh. The compact global height texture uses a 12-bit encoding, about 7.17 m per storage step. This is only encoding quantization, not the accuracy of the original altimetry. At the equator, the mesh has roughly 42 km between vertices. It is a planetary overview, not a rover-scale DEM.

## 2. Global colour imagery: NASA Ames / USGS Viking MDIM 2.1

**Product:** Viking MDIM 2.1 Colorized Global Mosaic.

Source: https://astrogeology.usgs.gov/search/map/Mars/Viking/MDIM21/Mars_Viking_MDIM21_ClrMosaic_global_232m

The original mosaic is approximately 231–232 m/pixel at the equator. The web application uses a reduced 1,024 × 512 texture for performance. It is a historical global colour base, not the original native-resolution file and not modern CTX or HiRISE coverage.

## 3. Jezero regional topography: USGS Mars 2020 CTX DEM

**Product:** M20 Jezero Crater CTX DEM, 20 m/pixel source.

- USGS product page: https://astrogeology.usgs.gov/search/map/mars_2020_science_investigation_ctx_dem_mosaic
- PDS4 label: https://astrogeology.usgs.gov/ckan/dataset/f8ef46b8-d512-4c46-b825-fe9633c38e1c/resource/5691ea08-1db4-4018-a341-e415e716add7/download/m20_jezerocrater_ctxdem_20m.xml
- Original GeoTIFF: https://planetarymaps.usgs.gov/mosaic/mars2020_trn/CTX/ScienceInvestigationMaps_JPL/M20_JezeroCrater_CTXDEM_20m.tif

The PDS label defines 4,456 samples by 5,067 lines, 20 m/pixel resolution, planetocentric coordinates, positive-east longitude, equirectangular projection and standard parallel 18.4663°. Its approximate footprint is 76.9974°E to 78.5826°E and 17.5805°N to 19.2902°N. Elevations are specified in metres. The cartography metadata does not explicitly identify a separate vertical datum.

App processing: the real CTX GeoTIFF was resampled to a compact 512 × 582 browser height texture and a matching display mesh. The display texture uses 8-bit grayscale encoding. This is not a 20 m-per-vertex mesh; the higher-resolution source is reduced for browser performance.

To reduce a visible seam between the regional patch and the global MOLA globe, the displayed CTX patch is vertically offset to match the MOLA value at one Jezero anchor coordinate. This is a visual alignment, not a formal conversion of the CTX product into the MOLA areoid datum. The original GeoTIFF is unchanged.

## 4. Jezero regional imagery: USGS CTX orthomosaic

**Product:** M20 Jezero Crater CTX orthomosaic, approximately 5.0 m/pixel source.

- PDS4 orthomosaic label: https://astrogeology.usgs.gov/ckan/dataset/f8ef46b8-d512-4c46-b825-fe9633c38e1c/resource/d139f28f-9976-40b1-aa55-49b78cebf055/download/m20_jezerocrater_ctxortho_mosaic_5m.xml
- Browse image: https://astrogeology.usgs.gov/ckan/dataset/f8ef46b8-d512-4c46-b825-fe9633c38e1c/resource/48957b9d-8281-4a93-b57a-c94cd0ba5dd8/download/m20_jezerocrater_ctxortho_mosaic_5m.jpg

The website serves a reduced browse image from the CTX orthomosaic. The displayed pixels do not retain the native 5 m/pixel resolution.

## 5. Broader high-resolution coverage and ground panoramas

- Caltech Global CTX 5 m SceneView: https://murray-lab.caltech.edu/CTX/V01/SceneView/
- NASA Mars Trek: https://trek.nasa.gov/marsbeta/
- NASA HiRISE catalogue: https://hirise.lpl.arizona.edu/
- JMARS planetary GIS: https://jmars.mars.asu.edu/
- Curiosity Bagnold Dunes full-circle panorama PIA21268: https://science.nasa.gov/photojournal/full-circle-vista-with-a-linear-shaped-martian-sand-dune/

The Bagnold view in this project is a real rover Navcam panorama displayed as a draggable horizontal image. Mars does not have continuous global ground-level Street View coverage. The in-project regional 3D mesh currently covers Jezero; other landmarks use global MOLA/Viking terrain, NASA image previews and links to higher-resolution orbital viewers.

## 6. Landscape and evidence cautions

- Olympus Mons and Tharsis Montes are giant shield-volcano examples; the local app globe shows these in global MOLA context.
- Valles Marineris and Hellas Planitia are major canyon and impact-basin examples; their local terrain is not yet packaged as a regional mesh in this site.
- Nili Patera and Bagnold are wind-built dune landscapes. Repeat orbital images and rover observations reveal active sand movement.
- North polar layered deposits are water-ice-rich and include dust layers. Seasonal frost is commonly CO₂.
- The south polar region contains water-ice deposits and a residual CO₂-rich cap. Brightness alone is not enough to classify a deposit as water ice.
- Phoenix observed shallow subsurface ice at Utopia Planitia.
- Three blue candidate ice markers in the project are user-provided placeholders and are not confirmed detections.
- Habitability, organics, candidate biosignatures and confirmed life are separate evidence categories; no Martian organism has been confirmed.

Use original mission products and their metadata for science, navigation or engineering analysis. This project is an educational visualisation.