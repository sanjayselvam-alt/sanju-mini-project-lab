# Mars Astrobiology 360°

A standalone interactive 3D Mars research and learning module using NASA MOLA topography and the NASA Ames / USGS Viking MDIM 2.1 global color mosaic.

## Live browser preview

https://sanjayselvam-alt.github.io/sanju-mini-project-lab/mars-astrobiology-360/

The page is delivered as a gzip-compressed HTML payload and expanded by the small browser entry point. Current browsers with `DecompressionStream`, WebGL2 and an internet connection for the pinned Three.js CDN are recommended.

## Planetary datasets

- **Elevation:** NASA Mars Global Surveyor (MGS) Mars Orbiter Laser Altimeter (MOLA) Mission Experiment Gridded Data Record (MEGDR), 16 pixels/degree product `MEGT90N000EB`. It stores signed 16-bit elevations in metres relative to the MOLA areoid. The app resamples the global grid to a 512 × 256 height field, preserving about 7.17 m of encoding quantization using a compact 12-bit lossless WebP texture.
- **Surface imagery:** Viking MDIM 2.1 colorized global mosaic, originally assembled by NASA Ames using Viking color imagery over the USGS MDIM 2.1 base. The public map cache is mosaicked and downsampled to a 1024 × 512 JPEG for browser rendering.
- **3D shape:** A 512 × 256 planetary mesh is displaced by the MOLA elevation values at 1:1 vertical scale, using Mars equatorial and polar reference radii. The model is global and intentionally not a rover-scale terrain reconstruction.

The global MOLA product has gaps and interpolated cells; its nominal input grid spacing is about 3.7 km at the equator. The displayed mesh is further resampled to a 512 × 256 grid (about 42 km per equatorial vertex), and the cached Viking imagery is reduced for fast browser delivery. Do not use this global visualization for landing-site engineering, precision navigation or local slope analysis.

Source and attribution:
- NASA PDS Geosciences Node, MOLA MEGDR products: https://pds-geosciences.wustl.edu/missions/mgs/megdr.html
- USGS Astrogeology, Viking MDIM 2.1 Colorized Global Mosaic: https://astrogeology.usgs.gov/search/map/Mars/Viking/MDIM21/Mars_Viking_MDIM21_ClrMosaic_global_232m
- Mosaic tile service attribution: USGS Astrogeology Science Center, NASA, JPL, Esri and Rice University.

The three blue water-ice candidate markers remain user-supplied and unverified; they are not NASA-confirmed ice detections. Habitability, potential biosignatures and confirmed life are kept distinct.

## Firebase Hosting deployment

This folder is configured to deploy to a **separate Hosting site** named `mars-astrobiology-360` inside Firebase project `sanju-projects-hub`. It does not target or replace the existing default site.

From Google Cloud Shell or a local terminal with Firebase CLI authenticated:

```bash
git clone https://github.com/sanjayselvam-alt/sanju-mini-project-lab.git
cd sanju-mini-project-lab/mars-astrobiology-360
firebase hosting:sites:create mars-astrobiology-360 --project sanju-projects-hub
firebase target:apply hosting mars-360 mars-astrobiology-360 --project sanju-projects-hub
firebase deploy --only hosting:mars-360 --project sanju-projects-hub
```

If the site already exists, skip the `hosting:sites:create` command and run the target and deploy commands.

Expected URL: `https://mars-astrobiology-360.web.app`
