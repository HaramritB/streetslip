# StreetSlip status

## Playable milestone

The primary macOS player runs Unity 6000.6.9f1, URP 17.6 and Metal on Apple Silicon. Launch Builds/Unity/StreetSlip.app. Street Race starts a four-car Seventh Avenue sprint with five checkpoints. Free Roam has six circulating drivers and parked cars. Driving and contacts are shared with a secondary SceneKit player. The BMW uses a 108,836-triangle player model and a 17,861-triangle traffic mesh. It has four separate wheel assemblies.

## Current district

The playable footprint is approximately 669 × 700 metres. There are 453 mapped building footprints. For 420 matched buildings the visible roofs, walls and setbacks come from the city's 2014 three-dimensional survey. The remaining footprints use published heights. The visual background includes the surveyed Empire State Building and 597 surrounding buildings. The camera can look up and around in the Unity player by dragging with the right mouse button.

The Broadway and Seventh Avenue frontages have 4,199 recessed glazing bays across 37 surveyed buildings. The district uses seven licensed facade photographs. Display cases flank recessed entrances, and theater canopies have modeled tops, soffits and downlights. The fictional campaigns and shops are artistic interpretations. Distant buildings use simpler facades.

The district has 2,939 residents from eight Microsoft Rocketbox models. There are 930 walkers, 728 pairs who take turns talking and listening, and 61 parked cars. Traffic and rivals use the BMW and a licensed 38,275-triangle Car Concept. The shared simulation uses 1,071 boundary edges and 7,520 building and fixture edges.

A Poly Haven sky panorama shows through the skyline. Dry asphalt is rough and diffuse. Separate visible water meshes reflect the sky and nearby signs. Export validation measured 4.07% puddle coverage, 99.903% area overlap with the official connected roadbed, and no exported lane paint or pool outside the roadway.

## Verification and handoff

Shared C# release checks passed on the final district geometry, including a clean sprint, brake/reverse, frame-rate-independent handling, bumper clearance, pedestrian blocking, solid collision and impulse transfer between two cars. In the traffic soak, all six cars reached all eight junctions in 190 seconds. The population sweep passed against other paths, parked cars and fixed edges. Build tooling and launchers for Amp, Claude Code and Codex were exercised locally.

The survey and skyline changes are in Tools/Assets and Sources/NYC, with baked results in StreetSlip/Assets/Resources/Midtown. The affected runtime code is in StreetSlip/Assets/Scripts, Shaders and Editor, and Native/Renderer.mm. See ASSET_MANIFEST.csv for licensing, source dates and publication considerations. The project has two vehicle bodies, one sprint, one dusk sky and a bounded road network. Public distribution and paid assets require owner approval.

Start the next slice by checking `git status -sb` and NEXT_TASKS.md. Normal rebuilds use the baked assets. Local screenshots, frame-time data and player logs are in Builds/Checks.

The November 20 Unity standalone replay in Builds/Checks/20261120-002651 passed on the Apple M3 Pro at 1920 × 1080. The driver finished first in 14.95 seconds, reached 112.2 km/h, switched to free roam, observed moving traffic and registered curb contact. In the 1,553 sampled race frames the median interval was 8.33 ms and the 95th percentile was 9.21 ms. Docs/Gameplay.jpg and Docs/Skyline.jpg show this build. The native window test in Builds/Checks/Native-20261120 reached 67.6 km/h with keyboard input and verified steering, impact and reset.

This slice finished the missing crowd textures, completed the asset manifest and player notices, corrected the tachometer and minimap pointer at scaled resolutions, and revised storefront depth and billboard placement. Changed files include Tools/Assets/broadway.py and build_midtown.py, the baked Midtown district and Unity materials, DriveHud.cs, Tests/Program.cs, the screenshots and handoff files. Shared C# checks now include all five mesh packs and all 18 poses for every placed model. The final road and population validators passed, including display-case footprints. Replay with Tools/unity verify.
