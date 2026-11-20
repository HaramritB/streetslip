# StreetSlip architecture

## Runtime

The primary player is a Unity 6.6 macOS standalone using URP 17.6 and Metal. `TimesSquare.unity` starts `MidtownDrive`, which loads the district, car and crowd from Unity Resources, constructs the scene, and connects the input, camera, HUD, audio and verification replay. `ProjectSetup.cs` configures materials and builds the standalone. Keep its serialized URP settings, scene GUIDs and Unity .meta files in Git.

## Driving, traffic and contacts

`DriveSession.cs` owns a fixed 120 Hz planar vehicle simulation. All moving cars share its acceleration, brake/reverse transition, steering, tire slip and chassis dimensions. Input accumulates against elapsed frame time. The chase camera, wheel rotation, steering angle, pitch and lean use the resulting vehicle state.

`StreetLife.cs` provides a separate driver for each rival or traffic car. Rivals follow the race checkpoints. Ambient traffic follows a loop with car-following and pedestrian yielding. Moving chassis exchange a normal impulse. Parked cars block vehicles; pedestrians use a capsule contact and step back from stationary cars blocking their path. People move on reserved sidewalk or crossing paths. The district baker verifies separation between paths before runtime.

Curbs, buildings and street furniture use baked horizontal collision edges. Street geometry and pedestrian paths have spatial indices. Vehicles use a capsule footprint and sampled contact points. This is level-road arcade driving. Street lamps and signage use base footprints, vehicles have no vertical crash or deformation model, and reserved paths constrain pedestrians' movement.

## Rendering and coordinates

The player can right-drag to turn the Unity chase camera toward rooftops and recentre by releasing. The local origin is near 40.757982° N, 73.985539° W. X increases east, Z south, and Y up. The Unity adapter flips Z and triangle winding. The shared .bytes files contain indexed vertices, normals and UVs grouped by material and district tile. Unity draws visible residents and traffic using instancing. Eight characters each have one idle, eight walking, five talking and four listening poses. Conversation partners face one another and alternate roles. Moving and parked cars share the same two traffic meshes, the BMW and Car Concept.

A 448 × 252 mirrored camera renders nearby architecture and signs into the wet-road shader. The photographed asphalt has a diffuse aggregate surface. Separate shallow pool meshes near mapped curbs sample the reflection with angle-dependent water reflectance, and the dry surface never samples the mirror. The panorama used for the sky is Poly Haven’s Kloppenheim 06 (Pure Sky). The primary camera handles the HDR environment response, dusk illumination, bloom and tone mapping. The second macOS presentation under Native/ uses SceneKit and its own HUD. Both players use identical C# physics and district assets.

## Offline assets

NYC Open Data extracts in Sources/NYC supply street alignments, widths, building footprints and roof heights. Sources/Architecture contains the converted Poly Haven module kit. The finished runtime data is in StreetSlip/Assets/Resources/Midtown. Asset provenance, author, source revisions and reuse terms are recorded in ASSET_MANIFEST.csv.

To regenerate the district from the checked-in extracts, use Python with NumPy, Shapely 2, mapbox-earcut and Pillow. Run the scripts in this order.

```sh
python3 Tools/Assets/build_midtown.py
python3 Tools/Assets/minimap.py
python3 Tools/Assets/validate_population.py
python3 Tools/Assets/validate_streets.py
```

The Blender importers in Tools/Assets convert source geometry. Pass the BMW OBJ to prepare_bmw.py with Blender's trailing `--` argument, then repeat with `--traffic-lod`. prepare_people.py and crowd_atlas.py take the Rocketbox repository root at the revision in the manifest. Both select the same eight adults in stable material order. prepare_facades.py takes the source Poly Haven glTF. Normal builds use the checked-in conversions and require neither Blender nor the original asset downloads.

Seven original CC0 exterior photographs are archived under Sources/Architecture/Urban. Run `python3 Tools/Assets/upper_stories.py` to reproduce their colour and emission maps. The district bake uses their window spacing to set the floor heights. The arched masonry is reserved for buildings below 48 metres.

Run prepare_concept.py in Blender with the Khronos Car Concept GLB to rebuild the alternate chassis.

## Survey geometry and streets

The NYC 3-D Building Model is a historical 2014 survey with wall, roof and ground rings in State Plane US survey feet. The offline extractor transforms XY with EPSG:2263 to WGS84, converts vertical feet to metres, and grounds each building. To renew the compact extracts, install pyproj and pass DA12_3D_Buildings_Merged.gml from the official archive to Tools/Assets/city_survey.py. Ordinary district bakes use the extracts under Sources/NYC.

The district builder matches a survey BIN to a current footprint if the overlap exceeds 78% of the larger footprint. It projects every accepted face onto its own plane for triangulation, including holes. Matching buildings use the union of both ground outlines for pedestrian reservations and ground-level vehicle collisions. The surrounding skyline uses more distant survey buildings in a separate rendering group.

The connected roadbed is the union of NYC pavement and intersection polygons inside the driveable bounds. The game uses the same boundary for pavement, curbs, contacts and its minimap. Markings and puddles are clipped to the road. Curb crossings and lamps are placed relative to the surveyed curb edge. The cook checks exported triangles against the original polygons. The actor simulation still follows a level road surface.

The survey supplies building shape, position and road boundaries. The source photographs for windows and storefronts are representative facades, and the signs are original game artwork. Street View imagery is excluded from baking under the standard Google Maps Platform restrictions.

Along Broadway and Seventh Avenue, window_bays.py replaces sections of 37 street-facing surveyed buildings with 4,199 modeled bays. Glazing sits 22–59 cm behind the wall plane. Sills, mullions and wall returns follow each facade plane and stop at the surveyed edges. The surveyed silhouette and the ground collision outline remain the basis for both players.
