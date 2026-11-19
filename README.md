# StreetSlip

Drive a BMW 1 Series M through Times Square at dusk. The Seventh Avenue sprint starts near West 47th Street and ends at West 42nd. Three AI opponents share the starting grid. Free Roam opens the surrounding street grid with six moving traffic cars.

![Seventh Avenue from the player's chase camera](Docs/Gameplay.jpg)

[View the skyline from the driver’s look-around camera](Docs/Skyline.jpg).

## Play on this Mac

Open `Builds/Unity/StreetSlip.app` in Finder. The Unity player includes the game assets and runtime. Select **Street Race** or **Free Roam** in the upper left corner. Accelerating starts the race clock.

| Action | Keyboard |
| --- | --- |
| Accelerate | W or Up |
| Brake, then reverse | S or Down |
| Steer | A and D or Left and Right |
| Handbrake | Space |
| Look around and up in Unity | Hold the right mouse button and drag. Release to recenter. |
| Restart the current mode | R |
| Switch modes and return to the starting area | T |
| Quit | Esc |

## Build from a clean checkout

Install Unity 6000.6.9f1 for Apple Silicon in Unity Hub with Mac build support and activate an editor license. From the repository root, run the commands below. The first editor import needs access to Unity's package registry. Geometry, materials and textures are included in Git.

```sh
Tools/unity build
open Builds/Unity/StreetSlip.app
```

`Tools/unity open` opens the project in the editor. The playable scene is `StreetSlip/Assets/Scenes/TimesSquare.unity`. If Unity is installed outside Hub's default location, set `UNITY_EDITOR` to the Unity executable.

## Verify

```sh
Tools/unity verify
dotnet run --project Tests/DriveChecks.csproj -c Release -p:NuGetAudit=false
```

The Unity replay launches the built player at 1920 × 1080. It drives the race, checks moving traffic and curb contact after switching modes, and saves screenshots, frame times and its result under `Builds/Checks`. The C# checks require the .NET 8 SDK. They also exercise braking, reverse, contacts, mesh integrity and a 190-second traffic loop. With Python and Shapely 2 installed, `python3 Tools/Assets/validate_population.py` checks overlaps throughout each pedestrian's path. With NumPy and Shapely installed, `python3 Tools/Assets/validate_streets.py` measures roadbed overlap and verifies that puddles and markings lie on the road.

A secondary SceneKit player runs the same C# simulation. Building it requires .NET 8 and Xcode Command Line Tools. Run `Tools/build-mac` and open `Builds/StreetSlip.app`. Its rendering and HUD differ from the primary Unity build.

## Resume development

Run one of `Tools/agent amp`, `Tools/agent codex` or `Tools/agent claude` from a terminal. Each launcher opens the corresponding installed CLI in this checkout. Before switching, record changed files, checks and the next command in the handoff files. Provider switching is manual. Optional image tools, including Amp Painter where available, require the account permissions and cost authorization described in the project brief.

Start with [agent instructions](AGENTS.md), [current status](PROJECT_STATUS.md) and [next tasks](NEXT_TASKS.md). The [architecture](ARCHITECTURE.md) describes the shared simulation and asset pipeline. Artist credits, sources, licenses and publication restrictions are in the [asset manifest](ASSET_MANIFEST.csv).
