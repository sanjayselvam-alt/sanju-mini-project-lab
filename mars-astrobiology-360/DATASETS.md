# Mars 360° data notes

## 1. NASA MGS MOLA MEGDR elevation

**Product:** MOLA Mission Experiment Gridded Data Record, 16 pixels/degree global grid (`MEGT90N000EB`).

**Source:** [NASA PDS Geosciences Node — MOLA MEGDR](https://pds-geosciences.wustl.edu/missions/mgs/megdr.html)  
**Product label:** [MEGT90N000EB PDS4 label](https://pds-geosciences.wustl.edu/mgs/urn-nasa-pds-mgs_mola_topography_derived/meg016/megt90n000eb.xml)  
**Raster:** [MEGT90N000EB image](https://pds-geosciences.wustl.edu/mgs/urn-nasa-pds-mgs_mola_topography_derived/meg016/megt90n000eb.img)

The PDS label defines a 5,760-column × 2,880-row equirectangular grid, planetocentric latitude, positive-east longitude, 16 pixels per degree, and signed big-endian 16-bit values in metres. The source describes topography as planetary radius minus the areoid radius and gives a product range of −8,177 m to +21,171 m. Some bins are interpolated where no MOLA observations exist.

For the web globe, values are spatially resampled to 512 × 256 and normalized to 12 bits. The high 8 bits are stored in the WebP red channel and the low 4 bits in the green channel. This yields about 7.17 m per encoding step; it does not imply that the source observations themselves have 7 m vertical accuracy. The app samples this height field bilinearly and adds the elevation in metres to the reference radii with no vertical exaggeration.

The render mesh also has 512 × 256 segments, so global geometry is deliberately simplified. It is not suitable for local slope measurements, rover route planning or engineering work.

## 2. NASA Ames / USGS Viking MDIM 2.1 colorized global mosaic

**Product:** Viking MDIM 2.1 Colorized Global Mosaic.  
**Source:** [USGS Astrogeology product page](https://astrogeology.usgs.gov/search/map/Mars/Viking/MDIM21/Mars_Viking_MDIM21_ClrMosaic_global_232m)

The original global product is described as approximately 231–232 m/pixel at the equator. The browser asset is not the native-resolution file: it is assembled from the public ArcGIS cached map service's level-4 tiles (about 5.21 km/pixel) and reduced to 1,024 × 512. It is intended as a consistent global color basemap, not detailed regional imagery.

The mosaic uses the Mars 2000 / MarsEC0 equirectangular map reference. Texture orientation is shifted by half a revolution so 0°E on the globe aligns with the map's central meridian. Service attribution: USGS Astrogeology Science Center, NASA, JPL, Esri and Rice University.

## 3. Interpretation cautions

- MOLA elevations are relative to the MOLA areoid, not a direct measure of current local surface pressure or subsurface depth.
- The Viking color mosaic is a historical global basemap; it should not be confused with modern high-resolution HRSC, HiRISE or rover imagery.
- The blue ice-candidate coordinates are user-provided points, not validated detections.
- Habitability is not evidence that life existed; no Martian organism has been confirmed.
