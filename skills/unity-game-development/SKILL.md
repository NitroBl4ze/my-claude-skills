---
name: unity-game-development
description: "Develop, debug or optimise a Unity game or editor workflow. Use for: Unity projects, packages, physics, UI Toolkit/uGUI, URP, sprites, multiplayer, IAP, ads, localisation, WebGL, XR."
---

# Unity game development

Develop, debug or optimise a Unity game or editor workflow.

## Workflow

1. Inspect Unity version, render pipeline, packages, target platform and relevant scene or prefab. Route the request to the matching subsystem below. Record a baseline or reproducible symptom before changing assets.
2. For UI, choose the system already used by the target screen. For physics, check layers, colliders, bodies and fixed timestep. For performance, profile on the target. For rendering or package migration, preserve a recoverable project state and test a representative scene first.
3. Deliver the project change or exact editor steps. Verify compilation, exercise the affected behaviour in Play Mode and state which target builds or device checks actually ran.

## Modes from the guide

Treat these names as request shortcuts. Apply the selected capability within this topic. A shortcut can be used in ordinary chat even when its original plugin is unavailable.

- `/new-unity-project` — Guides a new Unity project from concept to packages.
- `/craft-game-floors` — Makes a game playable and finished: core loop, art, juice, sound, menus.
- `/unity-cli` — Controls Unity Editors and projects from the command line.
- `/unity-pipeline` — Compiles, tests and plays a project through the pipeline package.
- `/unity-package-management` — Adds, removes and upgrades Unity packages.
- `/build-multiplayer-game` — Online multiplayer, from matchmaking to gameplay sync.
- `/build-live-game` — A live game backend on Unity Gaming Services.
- `/setup-vivox-voice-chat` — In-game voice and text chat.
- `/implement-in-app-purchases` — In-app purchases and subscriptions.
- `/levelplay-unity-integration` — Rewarded and interstitial ads through LevelPlay.
- `/manage-cloud-build` — Cloud build targets and failed-build diagnosis.
- `/localize-unity-project` — Languages, string tables and fonts.
- `/initialize-ai-navigation` — NavMesh surfaces, agents and obstacles.
- `/create-xr` — Sets a project up for XR and Quest.
- `/create-2d-physics` — Creates and fixes 2D physics.
- `/fix-3d-physics-collisions` — Fixes 3D collision, trigger and raycast problems.
- `/2d-pixel-perfect` — Crisp pixel-art rendering.
- `/create-tile-palette-or-rule-tiles` — Tile palettes and tiles that react to neighbours.
- `/sprite-editor` — Edits sprite slices, borders and pivots.
- `/sprite-segment-3x3grid` — Splits a sprite into a 3 by 3 grid by colour.
- `/manage-sprite-atlas` — Sprite atlas packing and platform settings.
- `/ui` — Routes a UI request to the right Unity UI system.
- `/ui-uitk` — UI Toolkit layouts and styles.
- `/ui-ugui` — uGUI canvases, layout groups and prefab UI.
- `/ui-imgui` — Editor windows and custom inspectors.
- `/optimize-text-mesh-pro` — Text rendering, memory and font setup.
- `/optimize-audio` — Audio memory, CPU cost and quality.
- `/audio-setup-mixers` — Routes audio sources into mixer groups.
- `/optimize-web` — Smaller, faster WebGL and WebGPU builds.
- `/urp-postprocessing` — Bloom, tonemapping and colour adjustments.
- `/migrate-birp-to-urp` — Moves a project from the Built-in pipeline to URP.
- `/validate-urp-render-graph-renderer-feature` — Reviews a URP render feature for errors.
- `/shader-graph-create-custom-node` — Custom Shader Graph nodes from HLSL code.
- `/build-gtk` — Graph tools and state machines with Graph Toolkit.
- `/asset-transformer-toolkit` — Imports 3D models and point clouds.
- `/generate-editor-search-query` — Finds assets and scene objects with Unity Search.
- `/project-auditor-fixes` — Finds and fixes issues with Project Auditor.

## Availability
No Unity Editor or Unity Hub was detected on this machine. Give exact editor steps and scripts,
and say which checks (compile, Play Mode, device builds) could not be run here.

## Working rules in this folder
- Activate the toolchain first: PowerShell `. .\scripts\env.ps1` (then `sa <script> ...`), or call
  `.venv\Scripts\python.exe scripts\<script>.py ...` directly. `sa doctor` shows what is installed.
- Put each job in `projects/<job-name>/`. Never overwrite source media; write new files.
- Check real tool and asset access before claiming an edit, render, measurement or generation.
  State what you verified and what still depends on the user (keys, footage, approvals, paid tools).
