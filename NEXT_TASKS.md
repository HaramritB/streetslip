# Next tasks

- [x] Ship the playable Unity sprint and free roam with sourced vehicle geometry, textured adults, and tests for vehicle, pedestrian and environment contact.
- [x] Import official NYC building surfaces and roadbeds. Match 420 district buildings, add the surrounding skyline and verify the exported pavement against the source.
- [x] Install the photographed dusk sky, remove reflections from asphalt, place isolated curbside puddles and clip road paint to the carriageway.
- [x] Add detailed frontage geometry, crowd conversations, additional billboard campaigns and a racing HUD. Check both modes in the built player.
- [x] Integrate a second freely licensed vehicle body for moving and parked traffic. Car Concept uses a single rigid chassis in both players.
- [ ] Source a second production-car model and articulate the wheels on moving traffic vehicles.
- [ ] Add another street race with a turn, and verify that all rivals finish when the player yields at an intersection.
- [ ] Collect licensed, location-specific frontage imagery for more Times Square addresses. Match the imagery to the building IDs before replacing representative windows or storefronts.
- [ ] Profile a five-minute drive through intersections across the district, including GPU and CPU timings. Test controller steering and bindings on hardware.

For resumption, read PROJECT_STATUS.md and run `git status -sb`. To replay the current binary locally, run `Tools/unity verify`. Use `Tools/unity build` first on a clean checkout.

Last verified on November 20 with Tools/unity verify, the shared C# tests, the population and roadway validators, and the native keyboard smoke test. The latest standalone replay and screenshots are recorded in PROJECT_STATUS.md.
