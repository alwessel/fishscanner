# Troubleshooting Guide

This guide covers common issues you might encounter while setting up and running FishScanner.

## Installation Issues

### Windows 11 on ARM

The OpenGL code does not work on Qualcomm Adreno graphics chips. As a workaround, run FishScanner in Ubuntu on WSL, see [Manual Setup](README.md#manual-setup).

### Homebrew Installation Fails
```
Error: Failed to install Homebrew
```
**Solutions:**
1. Check your internet connection
2. Run `xcode-select --install` to ensure developer tools are installed
3. Try the manual installation commands from the [Manual Setup](README.md#manual-setup) section

### Python Installation Issues
```
Error: Python 3.12 not found
```
**Solution on Windows:** Install Python 3.12 from [python.org](https://www.python.org/downloads/) and run `setup.cmd` again.

**Solutions on macOS:**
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

### Fish Does Not Appear
```
Markers in the image are not found
No fish added for photo: ...
```
**Solutions:**
1. Take the photo in good light, with the paper flat
2. Make sure the entire template with all four corner markers is visible
3. Use a photo in JPG, PNG or HEIC format. Files ending in `.jpeg` are ignored, rename them to `.jpg`

### Upload Page Does Not Open on the Phone
**Solutions:**
1. Make sure that the phone and the computer are in the same Wi-Fi. Guest networks often block connections between devices
2. Type the address with `http://`, not `https://`
3. On macOS, allow incoming connections for Python if the firewall asks. This applies to all programs that use this Python version, you can revoke it in System Settings > Network > Firewall
4. If the terminal shows `Upload page not available`, another program uses the port. Choose a different one:
```bash
UPLOAD_PORT=8080 ./run.sh
```

### Photo Is Rejected
- `Corner markers not found`: See [Fish Does Not Appear](#fish-does-not-appear)
- `The photo cannot be read`: The file is damaged or has more than 100 megapixels
- `The photo is larger than 10 MB`: Choose a lower resolution in the camera app
- `The ocean is full`: Delete photos from the `photos` folder, it can contain up to 100
- `Too many wrong passwords`: Wait 5 minutes or restart FishScanner

### Virtual Environment Issues

#### Activation Fails
```
Error: Failed to activate virtual environment
```
**Solution:** Run `./setup.sh` (macOS) or `setup.cmd` (Windows) again. Both delete the folder `venv` and create it again. On Linux, delete the folder and repeat step 2 of the [Manual Setup](README.md#manual-setup).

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
1. Install the optional performance package in the activated virtual environment:
```bash
python3 -m pip install PyOpenGL-accelerate
```
2. Close other resource-intensive applications
3. Remove photos from the `photos` folder, each fish takes additional time to draw

### Memory Issues
**Solutions:**
1. Remove old photos from the `photos` folder
2. Restart the application
3. Make sure you have enough free disk space

## Still Having Problems?

On macOS, `setup.log` and `fishscanner.log` contain the output of the last setup and the last run. On Windows, the messages are shown in the terminal.

The [issues page of jharsono](https://github.com/jharsono/fishscanner/issues) covers the version this project is based on. Problems with the fish detection may be described there.
