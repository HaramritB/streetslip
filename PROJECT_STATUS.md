# StreetSlip status

The Unity 6000.6.9f1 Metal standalone player and a second native Mac player both build on the M3 Pro. Unity Hub 4.0.1 and Blender 5.2.3 are installed. The shared simulation runs at 120 Hz.

The November 17 Unity gameplay replay completed a four-car race, switched to free roam, observed moving traffic and hit a curb. The first Unity screenshots exposed missing crowd draws and dark surfaces. Material/instancing corrections are in the working tree. The previous native capture shows the crowd and cars. The next verification must inspect actual Unity screenshots before accepting this visual milestone.

The district uses 453 NYC footprints, 75 road segments, 55 parked cars and 2,283 reserved pedestrian paths. Six Microsoft Rocketbox adults use the original walking and idle clips. The BMW and Poly Haven architectural kit were converted in Blender. Primary changes are under StreetSlip/Assets, Native, Tools/Assets and Tests. Local verification outputs are under Builds.

November 18 visual check. Build replay 20261118-174914 displayed the six crowd models, rival cars, photographic shops, corrected letters, and the in-bounds minimap in Unity. It finished first in 14.95 seconds at 1920 × 1080. A new isolated bumper test then caught a missing world-Z subtraction in actor contact resolution. The correction and an additional wet-asphalt reflection pass are being validated before the final checkpoint.

Replay 20261118-175353 passed with the bumper correction and wet asphalt. Isolated cases also verified momentum transfer and pedestrian and fixture clearance. The 190-second traffic soak exposed a pedestrian and driver yielding to each other on West 46th. StreetLife.cs now checks their relative movement and the remaining stopping distance. Rerun the C# soak, then build and replay Unity with the new contact shadows and clickable mode tabs.

All six traffic cars passed every junction in the 190-second soak. Unity replay 20261118-180144 passed the race, free roam and curb impact with 8.33 ms median and 8.96 ms p95 frame intervals. Mode tabs and contact shadows are present. The next visual pass is selection and integration of free sourced upper-story facades and verification in both players.

The photographed upper stories shipped in replay 20261118-180646. The M3 Pro finished the 1080p race in first place in 14.95 seconds. The median frame interval was 8.33 ms and p95 was 8.56 ms. Docs/Gameplay.jpg is from this playthrough. All six traffic vehicles completed their eight-junction loop. New owner requests are acquisition of official street and building survey details, a visible sky, and isolated puddle reflections. Next work is to inspect the NYC 3D archive, import the roadbed extract, and rebuild both renderers.
