# FishScanner

A magical application that brings your fish drawings to life in a virtual ocean! Draw a fish on paper, scan it, and watch it swim around with other fish in a beautiful underwater world. 

This project is based on the wonderful work by [David Svitov](https://github.com/david-svitov/fishscanner), who created the original FishScanner and the improved version of [jharsono](https://github.com/jharsono/fishscanner) that extends his creative vision to add support for HEIC images (from iPhones), live updates so you can add new fish without restarting the app, improve background detection, and make the experience even more delightful.

This version runs on Windows 11, macOS and Linux with Python 3.12.

![Run example](./images/img1.png)

## Installation (windows)

```cmd
git clone https://github.com/alwessel/fishscanner.git
cd fishscanner
REM Python 3.12 has to be installed already
setup.cmd
```

## Installation (macOS)

```bash
git clone https://github.com/alwessel/fishscanner.git
cd fishscanner
./setup.sh
```

## How to Use

1. Print a template
   - Choose any template from `ocean/patterns/fish_1.pdf` through `fish_5.pdf`
   - Each template has special markers in the corners for detection
   ![Scan example](./images/img2.jpg)

2. Draw your fish
   - Use any colors or designs you like
   - Keep your drawing inside the marked area
   - Make sure the corner markers stay visible

3. Add your fish
   - Take a photo of your drawing and save it to the `photos` folder
   - Supported formats: JPG, PNG and HEIC (iPhone photos)
   - Run the app: `./run.sh` (macOS) or `run.bat` (Windows). On Linux see [Manual Setup](#manual-setup)
   - The fish will appear automatically in the ocean, also while the app is running
   - Delete a photo to make its fish swim away

### Send photos from your phone

`./run.sh` also starts a web page for uploading photos:

1. Connect the phone and the computer to the same Wi-Fi. The hotspot of the phone works as well.
2. Open the address shown in the terminal in the browser of the phone, for example `http://192.168.1.20:8000`
3. Log in with the user name `fishscanner` and the password shown in the terminal. The password is a 6-digit number that changes with every start
4. Take a photo or choose existing ones. If the corner markers are not found, the page asks you to take the photo again

The page is available while FishScanner is running. A photo can have up to 10 MB. Uploads are rejected when the `photos` folder contains 100 photos, delete some to make room.

The connection is not encrypted, so only use the page in a network you trust. After 10 wrong passwords, a device is locked out for 5 minutes.

Set `UPLOAD_PORT` to use a different port:

```bash
UPLOAD_PORT=8080 ./run.sh
```

### Use a different folder

To use a different folder for the photos, set the environment variable `PHOTOS_PATH` before you start the app:

```bash
# macOS and Linux
PHOTOS_PATH=~/Pictures/fish ./run.sh
```

```cmd
REM Windows
set PHOTOS_PATH=C:\fish
run.bat
```

## Controls

- **Arrow Keys**: Use left and right arrow keys to switch between different ocean scenes
- **ESC**: Exit the application

## 2026 Changes

- `run.sh` starts a web page for uploading photos from a phone.
- Window, keyboard and main loop use GLFW instead of GLUT. macOS no longer needs XQuartz.
- The animation runs at 60 steps per second, also on faster displays.
- `setup.cmd` checks for Python 3.12 and verifies the installed packages.

## 2025 Changes

- Setup and run scripts for Windows
- Support for PNG photos and the `PHOTOS_PATH` variable
- Deleting a photo removes its fish
- Up to 500 fish at the same time

## 2024 Changes

### Core Improvements
- **Enhanced Fish Detection**:
  - Improved edge preservation using gradient-based detection
  - Better handling of red ink details (60% weighting vs standard 30%)
  - Optimized AR marker boundaries with padding and smooth transitions
  - Reduced marker interference using smaller detection areas (110px)

### Technical Updates
- **Modernized Graphics Pipeline**:
  - Improved state management and vertex array handling
  - Better performance with efficient filesystem monitoring
  - Updated dependencies for cross-platform compatibility

### User Experience
- **Streamlined Setup**:
  - One-click installation script
  - Automatic dependency management
  - Native Apple Silicon support
- **Real-time Updates**:
  - Instant fish appearance when photos are added
  - No app restart needed for new additions
  - Comprehensive error handling and troubleshooting

## Platform Compatibility

FishScanner is compatible with:
- macOS (both Apple Silicon and Intel)
- Windows
- Linux

### Platform-Specific Notes

#### macOS
- Works on both Apple Silicon and Intel processors
- No additional configuration needed

#### Windows
- Requires OpenGL drivers (typically pre-installed)
- May need to install Microsoft Visual C++ Redistributable if not already present
- Does not work on Windows on ARM with Qualcomm Adreno graphics, see the [Troubleshooting Guide](TROUBLESHOOTING.md#windows-11-on-arm)

#### Linux
- Has no setup script, follow the [Manual Setup](#manual-setup)

All core dependencies (numpy, OpenCV, PyOpenGL, etc.) are cross-platform compatible.

## Troubleshooting

Having issues? Check these common solutions:

1. **First time setup fails**
   - Make sure you're connected to the internet
   - Try running the commands in the [Manual Setup](#manual-setup) section

2. **App doesn't start**
   - Run `./setup.sh` (macOS) or `setup.cmd` (Windows) again to recreate the virtual environment
   - Check that your graphics driver supports OpenGL

For detailed solutions to these and other issues, see our [Troubleshooting Guide](TROUBLESHOOTING.md).

## Manual Setup

If you prefer manual installation or the setup script fails:

1. Install system dependencies:
```bash
# macOS
brew install python@3.12
# Ubuntu 24.04, also on WSL
sudo apt-get install python3.12 python3.12-venv libgl1 libglib2.0-0
```

2. Set up Python:
```bash
# macOS and Linux
python3.12 -m venv venv
source venv/bin/activate
python3 -m pip install -r requirements.txt
```

```cmd
REM Windows
py -3.12 -m venv venv
venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

3. Configure environment (only for Ubuntu on WSL):
```bash
echo "export PYOPENGL_PLATFORM=glx" >> ~/.bashrc
# Open a new terminal afterwards
```

4. Start the main script in the activated environment, press ESC to stop:
```bash
python main_ocean.py
```


## Project Structure

- `ocean/patterns/`: Fish templates for printing
- `photos/`: Place your scanned fish drawings here
- `engine/`: Core application code
- `ocean/`: Example aquarium implementation
- `main_ocean.py`: Start of the application
- `upload_server.py`: Web page for uploading photos from a phone
