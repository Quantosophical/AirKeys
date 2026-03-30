# AIRKEYS V3

AIRKEYS is a production-ready Python desktop application that transforms your webcam into an expressive, hand-tracked air piano and synthesizer. 
Using advanced computer vision via MediaPipe and a customized high-fidelity FM modeling audio engine, AIRKEYS lets you play music seamlessly simply by moving your hands in the air.

## Features

- **Webcam Hand Tracking**: Play notes completely touch-free!
- **High-Fidelity Audio Engine**: Advanced FM modeling synthesizer for premium, zero-latency sound generation.
- **Interactive UI & Visualizer**: On-screen dynamic visualizer matching your performance with an intuitive main menu.
- **Hand-Calibration Sequence**: On-device start-up calibration ensuring robust hand tracking specific to your palm length.
- **Built-in Metronome**: Easy-to-use metronome for precise timing during performances.
- **Recording & Playback**: Real-time performance recording, audio playback within the app, and `.wav` exporting. 
- **Production Ready**: Fully packaged utilizing PyInstaller to run as a standalone Windows executable.

## Installation

AIRKEYS requires Python 3.8 to 3.11.

You can easily set up your environment by running the included `setup.bat` (Windows) or `setup.sh` (macOS/Linux) scripts, which will automatically install dependencies via pip.

```bash
# Windows
setup.bat

# macOS/Linux
sh setup.sh
```

### Manual pip installation

If you prefer installing dependencies manually:
```bash
pip install opencv-python mediapipe pygame-ce midiutil pedalboard soundfile numpy scipy
```

## How to Play

Run the main application script:

```bash
python airkeys.py
```

1. Select your preferred webcam input from the main menu.
2. Click **Start** to trigger the Hand-Calibration sequence.
3. Hold your hands flat toward the camera until calibration completes.
4. An overlay and particle visualizer will appear. Play notes naturally and experiment with height and depth to control velocity and sustain.

### Keyboard Controls

While in Play Mode, use these hotkeys to navigate the app and control recording:

- **`F`** - Toggle Fullscreen Mode
- **`R`** - Toggle Recording (Start / Stop)
- **`P`** - Playback the current recording
- **`E`** - Export the current recording to a WAV file
- **`M`** - Toggle the Built-in Metronome
- **`S`** - Take a Screenshot (saved to the `screenshots/` directory)
- **`ESC`** - Return to Main Menu

## Building to Executable (Windows)

To package AIRKEYS into a standalone double-clickable `.exe` file without requiring users to have Python installed, use the included PyInstaller specifications.

```bash
build.bat
```

The compiled application will be generated inside the `dist/` directory.

## License

MIT License. Feel free to fork, modify, and improve the project!
