# Next tasks

- [x] Ship the playable Unity sprint and free roam with sourced vehicle geometry, textured adults, and tests for vehicle, pedestrian and environment contact.
- [x] Import official NYC building surfaces and roadbeds. Match 420 district buildings, add the surrounding skyline and verify the exported pavement against the source.
- [x] Install the photographed dusk sky, remove reflections from asphalt, place isolated curbside puddles and clip road paint to the carriageway.
- [ ] Next development slice: vary traffic vehicles with a second freely licensed production-car mesh. Check provenance and exterior detail in ASSET_MANIFEST.csv, then record wheel pivots and validate both moving and parked instances.
- [ ] Add another street race with a turn, and verify that all rivals finish when the player yields at an intersection.
- [ ] Collect licensed, location-specific frontage imagery for more Times Square addresses. Match the imagery to the building IDs before replacing representative windows or storefronts.
- [ ] Profile a five-minute drive through intersections across the district, including GPU and CPU timings. Test controller steering and bindings on hardware.

For resumption, read PROJECT_STATUS.md and run `git status -sb`. To replay the current binary locally, run `Tools/unity verify`. Use `Tools/unity build` first on a clean checkout.

Active slice: revise the Seventh Avenue storefronts, advertising, crowd activities, vehicle presentation, road surface, sky and driving HUD. Verify against the previous gameplay capture.
