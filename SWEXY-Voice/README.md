# SWEXY Voice

Windows real-time microphone tone processor focused on a deeper, fuller voice.

## Features
- Dark SWEXY HUD with live input-level meter
- Bass boost, warmth, clarity, microphone gain, compression and output controls
- Save and load custom sound profiles
- Select a physical microphone and an output endpoint
- Windows EXE build through GitHub Actions

## Global voice routing
SWEXY sends processed microphone audio to the selected output device. To make Discord, games and other voice apps receive the processed signal, install a virtual audio cable separately (for example, VB-Audio Virtual Cable).

1. Install a virtual audio cable. Restart Windows if its installer requests it.
2. Open SWEXY.
3. Set Real microphone to your actual microphone.
4. Set Virtual cable output to the cable playback/input endpoint (often named CABLE Input).
5. Press START SWEXY.
6. In Discord or the game's voice settings, choose the cable recording/output endpoint (often named CABLE Output) as the microphone.
7. Use headphones to prevent feedback.

Device endpoint names vary by driver and Windows language. Do not select the physical microphone as both input and output.

## Build
Open the repository Actions tab, choose Build SWEXY Voice, and download the SWEXY-Windows artifact after a successful run. The workflow also uploads a standalone EXE artifact.

## Run from source
Python 3.11 is recommended:
    py -m pip install -r requirements.txt
    py swexy.py

## Notes
- This first release is an EQ and dynamics processor, not a formant-preserving pitch shifter or voice clone.
- The selected input and output devices must support a common 48 kHz stream. If the stream fails to open, check Windows audio-device settings and driver sample rates.
- Start with moderate gain and increase bass gradually to avoid distortion.
