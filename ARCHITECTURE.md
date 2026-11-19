# StreetSlip architecture

## Runtime

The primary player is a Unity 6.6 macOS standalone using URP 17.6 and Metal. `TimesSquare.unity` starts `MidtownDrive`, which loads the district, car and crowd from Unity Resources, constructs the scene, and connects the input, camera, HUD, audio and verification replay. `ProjectSetup.cs` configures materials and builds the standalone. Keep its serialized URP settings, scene GUIDs and Unity .meta files in Git.

## Driving, traffic and contacts

`DriveSession.cs` owns a fixed 120 Hz planar vehicle simulation. All moving cars share its acceleration, brake/reverse transition, steering, tire slip and chassis dimensions. Input accumulates against elapsed frame time. The chase camera, wheel rotation, steering angle, pitch and lean use the resulting vehicle state.

`StreetLife.cs` provides a separate driver for each rival or traffic car. Rivals follow the race checkpoints. Ambient traffic follows a loop with car-following and pedestrian yielding. Moving chassis exchange a normal impulse. Parked cars block vehicles; pedestrians use a capsule contact and step back from stationary cars blocking their path. People move on reserved sidewalk or crossing paths. The district baker verifies separation between paths before runtime.

Curbs, buildings and street furniture use baked horizontal collision edges. Street geometry and pedestrian paths have spatial indices. Vehicles use a capsule footprint and sampled contact points. This is level-road arcade driving. Street lamps and signage use base footprints, vehicles have no vertical crash or deformation model, and reserved paths constrain pedestrians' movement.

## Rendering and coordinates

The local origin is near 40.757982° N, 73.985539° W. X increases east, Z south, and Y up. The Unity adapter flips Z and triangle winding. The shared .bytes files contain indexed vertices, normals and UVs grouped by material and district tile. Unity draws visible residents and traffic using instancing. Characters use one idle pose and eight sampled walking poses per model. A lower-detail chassis serves parked cars and moving opponents. Both car meshes derive from the same licensed BMW source.

A 448 × 252 mirrored camera renders nearby architecture and signs into the wet-road shader. The ground material combines that reflection with photographed asphalt and roughness. The primary camera handles the HDR environment response, dusk illumination, bloom and tone mapping. The second macOS presentation under Native/ uses SceneKit and its own HUD. Both players use identical C# physics and district assets.

## Offline assets

NYC Open Data extracts in Sources/NYC supply street alignments, widths, building footprints and roof heights. Sources/Architecture contains the converted Poly Haven module kit. The finished runtime data is in StreetSlip/Assets/Resources/Midtown. Asset provenance, author, source revisions and reuse terms are recorded in ASSET_MANIFEST.csv.

To regenerate the district from the checked-in extracts, use Python with NumPy, Shapely 2, mapbox-earcut and Pillow. Run the scripts in this order.

```sh
python3 Tools/Assets/build_midtown.py
python3 Tools/Assets/minimap.py
python3 Tools/Assets/validate_population.py
```

The Blender importers in Tools/Assets convert source geometry. Pass the BMW OBJ to prepare_bmw.py with Blender's trailing `--` argument, then repeat with `--traffic-lod`. prepare_people.py and crowd_atlas.py take the Rocketbox repository root at the revision in the manifest. Both select the same six adults in stable material order. prepare_facades.py takes the source Poly Haven glTF. Normal builds use the checked-in conversions and require neither Blender nor the original asset downloads.

Four original CC0 exterior photographs are archived under Sources/Architecture/Urban. Run `python3 Tools/Assets/upper_stories.py` to reproduce their colour and emission maps. The district bake uses their window spacing to set the floor heights. The arched masonry is reserved for buildings below 48 metres.
