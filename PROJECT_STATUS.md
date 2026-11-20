# StreetSlip status

## Playable milestone

The primary macOS player runs Unity 6000.6.9f1, URP 17.6 and Metal on Apple Silicon. Launch Builds/Unity/StreetSlip.app. Street Race starts a four-car Seventh Avenue sprint with five checkpoints. Free Roam has six circulating drivers and parked cars. Driving and contacts are shared with a secondary SceneKit player. The BMW uses a 108,836-triangle player model and a 17,861-triangle traffic mesh. It has four separate wheel assemblies.

## Current district

The playable footprint is approximately 669 × 700 metres. There are 453 mapped building footprints. For 420 matched buildings the visible roofs, walls and setbacks come from the city's 2014 three-dimensional survey. The remaining footprints use published heights. The visual background includes the surveyed Empire State Building and 597 surrounding buildings. The camera can look up and around in the Unity player by dragging with the right mouse button.

There are 2,283 residents from six licensed Microsoft Rocketbox models, including 709 with walking paths, and 56 parked cars. The sidewalks and street actors have reserved positions or physical contacts. The simulation uses 1,071 boundary edges and 6,072 building and fixture edges. Duffy Square and One Times Square anchor the district. Upper stories use four CC0 facade photographs; street-level doors, windows, cornices and store interiors use sourced geometry or photographs. The shops, advertisements and window lighting are artistic interpretations.

A Poly Haven sky panorama shows through the skyline. Dry asphalt is rough and diffuse. Separate visible water meshes reflect the sky and nearby signs. Export validation measured 4.07% puddle coverage, 99.903% area overlap with the official connected roadbed, and no exported lane paint or pool outside the roadway.

## Verification and handoff

Shared C# release checks passed on the final district geometry, including a clean sprint, brake/reverse, frame-rate-independent handling, bumper clearance, pedestrian blocking, solid collision and impulse transfer between two cars. In the traffic soak, all six cars reached all eight junctions in 190 seconds. The population sweep passed against other paths, parked cars and fixed edges. Build tooling and launchers for Amp, Claude Code and Codex were exercised locally.

The survey and skyline changes are in Tools/Assets and Sources/NYC, with baked results in StreetSlip/Assets/Resources/Midtown. The affected runtime code is in StreetSlip/Assets/Scripts, Shaders and Editor, and Native/Renderer.mm. See ASSET_MANIFEST.csv for licensing, source dates and publication considerations. The project has one vehicle body, one sprint, one dusk sky and a bounded road network. Public distribution and paid assets require owner approval.

Start the next slice by checking `git status -sb` and NEXT_TASKS.md. Normal rebuilds use the baked assets. Local screenshots, frame-time data and player logs are in Builds/Checks.

The final Unity standalone replay, Builds/Checks/20261119-000746, passed on the Apple M3 Pro at 1920 × 1080. It finished first in 14.95 seconds, reached 112.1 km/h, switched to free roam, observed moving traffic and registered curb contact. Across 1,554 warmed-up race frame intervals, the median was 8.33 ms and the 95th percentile was 8.36 ms. Docs/Gameplay.jpg and Docs/Skyline.jpg are direct captures from this run. The separate native window test in Builds/NativeFinal reached 67.6 km/h with keyboard input and verified steering, impact and reset.

In progress, November 19: rebuilding the Times Square street-level presentation against the owner's photo. Active files are the district and crowd asset bakers, shared pedestrian simulation, Unity materials and HUD. Baseline is the verified 00:07 replay. Next command is the district bake and standalone replay after the new assets are installed.
