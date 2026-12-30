#!/bin/bash

# Exit on error, undefined variables, and pipe failures
set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PYTHON_VERSION="3.12"
LOG_FILE="fishscanner.log"
REQUIRED_DIRS=("photos" "ocean/patterns")
upload_pid=""

# Logging setup
exec 1> >(tee -a "$LOG_FILE")
exec 2> >(tee -a "$LOG_FILE" >&2)

# Function to show progress
show_progress() {
    echo -e "${BLUE}$1${NC}"
}

# Function to show error and exit
error_exit() {
    echo -e "${RED}Error: $1${NC}"
    echo "Check $LOG_FILE for details"
    exit 1
}

# Function to show warning
show_warning() {
    echo -e "${YELLOW}Warning: $1${NC}"
}

# Function to check if virtual environment exists and is valid
check_venv() {
    [ -d "venv" ] && [ -f "venv/bin/activate" ] && [ -f "venv/bin/python3" ]
}

# Function to check Python version
check_python_version() {
    local version
    version=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    [[ "$version" == "$PYTHON_VERSION" ]]
}

# Function to check OpenGL
check_opengl() {
    python3 -c "import OpenGL.GL" 2>/dev/null
}

# Function to check required directories
check_directories() {
    for dir in "${REQUIRED_DIRS[@]}"; do
        if [ ! -d "$dir" ]; then
            error_exit "Required directory '$dir' not found"
        fi
    done
}

# Function to stop the upload page, runs whenever the script ends
stop_upload_server() {
    if [ -n "$upload_pid" ]; then
        kill "$upload_pid" 2>/dev/null || true
    fi
}

# Main function
main() {
    show_progress "🐠 Starting FishScanner..."
    echo "Log file: $LOG_FILE"
    
    # Clear log file
    > "$LOG_FILE"
    
    # Check if we're in the right directory
    if [ ! -f "main_ocean.py" ]; then
        error_exit "main_ocean.py not found. Please run this script from the FishScanner directory"
    fi
    
    # Check required directories
    check_directories
    
    # Check virtual environment
    if ! check_venv; then
        error_exit "Virtual environment not found or invalid. Please run ./setup.sh first"
    fi
    
    # Activate virtual environment
    source venv/bin/activate || error_exit "Failed to activate virtual environment. Please run ./setup.sh to recreate it"
    
    # Verify Python version
    if ! check_python_version; then
        error_exit "Wrong Python version (expected $PYTHON_VERSION). Please run ./setup.sh to fix Python environment"
    fi
    
    # Verify OpenGL
    if ! check_opengl; then
        error_exit "OpenGL not working properly. Please run ./setup.sh to reinstall the Python packages"
    fi
    
    # Start the web page for photos from a phone. FishScanner also runs without it.
    trap stop_upload_server EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    trap 'exit 129' HUP
    python3 -u upload_server.py &
    upload_pid=$!

    # Run the application
    show_progress "Starting FishScanner application..."
    exit_code=0
    # -u shows messages immediately, otherwise they appear when the app ends
    python3 -u main_ocean.py || exit_code=$?

    # Exit code 0 means normal termination (ESC pressed or window closed)
    if [ $exit_code -eq 0 ]; then
        echo -e "\nThanks for using FishScanner!"
        exit 0
    else
        echo -e "\nFishScanner encountered an error (exit code: $exit_code)"
        exit $exit_code
    fi
}

# Run main function
main
