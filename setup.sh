#!/bin/bash
echo "==================================================="
echo "AIRKEYS Setup - Hand-tracked Piano Synthesizer"
echo "==================================================="

echo "Checking Python installation..."
if ! command -v python3 &> /dev/null
then
    echo "Error: Python 3 is not installed or not in PATH."
    exit
fi

echo ""
echo "Installing requirements via pip..."
python3 -m pip install --upgrade pip
python3 -m pip install opencv-python mediapipe pygame-ce midiutil pedalboard soundfile numpy scipy

echo ""
echo "Setup complete. You can now run AIRKEYS!"
echo "Command: python3 airkeys.py"
