# Mars Astrobiology 360°

A standalone interactive 3D Mars research and learning module.

## Browser preview

After the repository's GitHub Pages workflow publishes the folder, open:

`https://sanjayselvam-alt.github.io/sanju-mini-project-lab/mars-astrobiology-360/`

The module is stored as a gzip-compressed HTML payload and expanded by the small browser entry point. Use a current browser with `DecompressionStream` support and an internet connection for the Three.js CDN.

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

## Scientific limitations

- Terrain appearance is procedurally generated for educational visualization, not a georeferenced NASA DEM or calibrated global image mosaic.
- The three candidate ice coordinates supplied for the module are unverified hypotheses. Their depth units and reference surfaces were not supplied.
- Habitability, potential biosignatures and confirmed life are treated as distinct scientific claims.
