# Environment survey • 2026-12-19
Windows / PowerShell. Workspace D:\car-rover\NOVATEST began with one PNG expression sheet. The containing rover repository supplies the parent README, latest journal (Dec 18) and bench log. Read them from the parent. No rover build, serial probe or physical device used.

## Discovery evidence
- Get-Command for kicad, kicad-cli, pcbnew, pio, platformio, idf.py, arduino-cli, wokwi-cli, python, py, node, npm, git, ngspice, FreeCAD, openscad, code, g++, clang++, cl, cmake, magick and inkscape plus Get-ChildItem on program and user tools directories. PATH contained PlatformIO, Python, Node/npm, Git and VS Code among those tools.
- D:/KiCad/bin/kicad-cli.exe version → 10.0.8 (HKCU settings write denied, version returned). D:/KiCad/bin/python.exe -c "import pcbnew;print(pcbnew.GetBuildVersion())" → 10.0.8. System Python can't import pcbnew or kipy. No standalone ngspice command found. KiCad's ngspice.dll resolves ngSpice_Init via ctypes.
- pio --version → 6.2.0. Existing espressif32 and native platforms, Arduino framework, Xtensa ESP32-S3 and RISC-V tools in ~/.platformio. No standalone idf.py found. Arduino IDE bundled CLI at ~/AppData/Local/Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe version → 1.2.0. Arduino15 has esp32, esp8266 and arduino package folders.
- python -V → 3.14.4, node -v → 20.20.2, git --version → 2.53.0.windows.2. Python module discovery found numpy, scipy, PIL, reportlab, playwright. No shapely, cadquery, trimesh or svgwrite. No FreeCAD or OpenSCAD executables found in searched locations. Use parametric source and direct mesh generation.
- code --list-extensions --show-versions returned the inventory with a denied log directory warning. [53 extension registrations](docs/extensions.txt) extracted from ~/.vscode/extensions/extensions.json. Includes Wokwi 5.0.0, ESP-IDF, PlatformIO, serial monitor, C++, WaveTrace and Teleplot. No Wokwi CLI found. Extension presence does not establish license or simulator execution.
- Python sync_playwright Chromium launch initially failed (expects build 1223). Explicit executable_path to installed chromium_headless_shell-1259 launched Chromium 160.0.8195.19.
- Session MCP inventory via ALL_TOOLS, plus CUA and skill catalog. Available families include Codex Apps (Space, Sites, document control, automations, video, pets, plugin management, safety), Node REPL, REA and Sahla. No dedicated EDA/MCAD or flashing server exposed. Skills include frontend-design (used), UI/UX, CSS animation, design reviews, browser/computer use, documents, PDF, slides, spreadsheet, reverse engineering, and marketing. Local CLI tools and offline browser files suit this project. No external deployment.

Absence means not discovered in this environment. Check the phase evidence for actual builds and validation. No software installation requested or performed by discovery.

## Follow-up checks

The existing MSYS2 installation at D:/msys64/ucrt64/bin supplied g++ 16.2.0 outside PATH. The native C++ tests ran with it. Both PlatformIO environments built using Espressif32 7.0.1. The embedded Python in KiCad ran pcbnew and loaded ngspice-46 for an actual transient analysis. The installed system Python also ran PyMuPDF, NumPy, SciPy and Playwright. See [build evidence](firmware/VALIDATION.md) and [test results](docs/TESTS.md).
