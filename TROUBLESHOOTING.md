# Troubleshooting Guide

This guide covers common issues you might encounter while setting up and running FishScanner.

## Installation Issues

### windows 11 on arm 

Currently the opengl code is not working an a Qualcomm Adrena graphic chip. As a workaround you can use wsl to start ubunutu and run it from there.

### Homebrew Installation Fails
```
Error: Failed to install homebrew
```
**Solutions:**
1. Check your internet connection
2. Run `xcode-select --install` to ensure developer tools are installed
3. Try the manual installation commands from the [Manual Setup](README.md#manual-setup) section

### Python Installation Issues
```
Error: python@3.12 is already installed
```
**Solutions:**
1. Try unlinking and relinking Python:
```bash
brew unlink python@3.12
brew link python@3.12
```
2. Verify Python installation:
```bash
python3.12 --version
```

### Leftovers from the XQuartz version
Earlier versions needed XQuartz and freeglut on macOS. Both are no longer used by FishScanner.

- Remove the line `export DISPLAY=:0` from `~/.zshrc`. It was added by the old `setup.sh`.
- If no other application needs them, uninstall the packages:
```bash
brew uninstall freeglut glfw
brew uninstall --cask xquartz
```

## Runtime Issues

### OpenGL and Window Errors

#### Could not open a window with OpenGL
FishScanner needs OpenGL 2.1 on macOS and OpenGL 3.3 with compatibility profile on Windows and Linux.

**Solutions:**
1. Update your graphics driver (Windows, Linux) or system software (macOS)
2. On Ubuntu with WSL, use X11:
```bash
export PYOPENGL_PLATFORM=glx
```

#### Black screen, graphical glitches or crashes
**Solutions:**
1. Update your graphics driver or system software
2. Run the setup script again to reinstall the Python packages

### Camera Problems

#### Camera Not Found
```
Error: Camera device not available
```
**Solutions:**
1. Grant camera permissions:
   - System Settings → Privacy & Security → Camera
   - Enable for Terminal/IDE you're using
2. Try different camera IDs:
   - Open `main_ocean.py`
   - Change `camera_id` parameter (try 0, 1, or 2)

#### Poor Fish Detection
**Solutions:**
1. Ensure good lighting conditions
2. Keep corner markers clearly visible
3. Hold the paper steady and flat
4. Make sure the entire template is visible in the camera

### Virtual Environment Issues

#### Activation Fails
```
Error: cannot activate virtual environment
```
**Solutions:**
1. Recreate the virtual environment:
```bash
rm -rf venv
python3.12 -m venv venv
source venv/bin/activate
```
2. Install dependencies again:
```bash
python3 -m pip install -r requirements.txt
```

#### Missing Dependencies
```
ModuleNotFoundError: No module named '...'
```
**Solutions:**
1. Make sure virtual environment is activated (you should see `(venv)` in terminal)
2. Reinstall dependencies:
```bash
python3 -m pip install -r requirements.txt --force-reinstall
```

## Performance Optimization

### Slow Performance
**Solutions:**
1. Install optional performance package:
```bash
python3 -m pip install PyOpenGL-accelerate
```
2. Close other resource-intensive applications
3. Ensure good lighting for better fish detection

### Memory Issues
**Solutions:**
1. Remove old photos from the `photos` folder
2. Restart the application
3. Make sure you have enough free disk space

## Still Having Problems?

If you're still experiencing issues:
1. Check the [issues page](https://github.com/jharsono/fishscanner/issues) for similar problems
2. Create a new issue with:
   - Description of the problem
   - Steps to reproduce
   - Error messages
   - Your system information (OS version, Python version)
