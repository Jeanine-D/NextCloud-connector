#!/bin/bash
# filepath: /Users/jeanine/Programing/CloudSync/Repo/NextCloud-connector/install.sh

set -e

echo "=================================="
echo "NextCloud-Connector Installation"
echo "=================================="
echo ""

# Color definitions
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Ensure the script is run with sudo
  if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}Error: Installation requires root privileges. Please run it with sudo."
    exit 1
  fi

# Check if Python 3 is installed
echo "Checking Python installation..."
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Error: Python 3 is not installed. Please install Python 3 first.${NC}"
    exit 1
fi

# Check Python version is at least 3.14
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 13 ]); then
    echo -e "${RED}Error: Python 3.14 or higher is required. Found: $PYTHON_VERSION${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Python 3 found: $PYTHON_VERSION${NC}"

# Check if pip is installed
echo "Checking pip installation..."
if ! command -v pip3 &> /dev/null; then
    echo -e "${RED}Error: pip3 is not installed. Please install pip3 first.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ pip3 found${NC}"

# Get the absolute path of the script directory
SCRIPT_DIR=$( cd -P "$( dirname "$SOURCE" )" >/dev/null 2>&1 && pwd )
APPNAME="NextCloud-connector"
INSTALL_PATH="/usr/local/$APPNAME"
SRC_PATH="$SCRIPT_DIR/src"
BINPATH="/usr/local/bin"
VENV_PATH="$INSTALL_PATH/venv_$APPNAME"

# Check if requirements.txt exists
if [ ! -f "$SCRIPT_DIR/install/requirements.txt" ]; then
    echo -e "${RED}Error: requirements.txt not found in $SCRIPT_DIR${NC}"
    exit 1
fi

# Copying files from source path to install path
echo "Copying files from $SRC_PATH to $INSTALL_PATH..."
if [[ -d $INSTALL_PATH ]]; then
    rm -rf "$INSTALL_PATH" > /dev/null
    show_loader "\tRemoving existing installation found at $INSTALL_PATH"
  fi
mkdir -p "$INSTALL_PATH"
cp -r "$SRC_PATH/"* "$INSTALL_PATH/"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Files copied successfully from $SRC_PATH to $INSTALL_PATH${NC}"
else
    echo -e "${RED}Error: Failed to copy files${NC}"
    exit 1
fi




# Create virtual environment
echo ""
echo "Creating Python virtual environment..."
if [ -d "$VENV_PATH" ]; then
    echo -e "${YELLOW}Virtual environment already exists. Removing old venv...${NC}"
    rm -rf "$VENV_PATH"
fi

python3 -m venv "$VENV_PATH"



if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Virtual environment created successfully${NC}"
else
    echo -e "${RED}Error: Failed to create virtual environment${NC}"
    exit 1
fi

# Activate virtual environment
echo "Activating virtual environment..."
source "$VENV_PATH/bin/activate"

# Upgrade pip in venv
echo "Upgrading pip..."
pip install --upgrade pip

# Install Python dependencies from requirements.txt
echo ""
echo "Installing Python dependencies from requirements.txt..."
VENV_PATH/bin/python -m pip install -r "$SCRIPT_DIR/install/requirements.txt"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Python dependencies installed successfully${NC}"
else
    echo -e "${RED}Error: Failed to install Python dependencies${NC}"
    exit 1
fi

# Check if Node.js is installed
echo ""
echo "Checking Node.js installation..."
if ! command -v node &> /dev/null; then
    echo -e "${YELLOW}Node.js is not installed. Installing Node.js...${NC}"
    
    # Detect OS and install Node.js accordingly
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Check if running on Raspberry Pi or Debian-based system
        if [ -f /etc/debian_version ]; then
            curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
            sudo apt-get install -y nodejs
        else
            echo -e "${RED}Please install Node.js manually for your Linux distribution${NC}"
            exit 1
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        if command -v brew &> /dev/null; then
            brew install node
        else
            echo -e "${RED}Please install Node.js manually from https://nodejs.org/${NC}"
            exit 1
        fi
    else
        echo -e "${RED}Please install Node.js manually from https://nodejs.org/${NC}"
        exit 1
    fi
fi

NODE_VERSION=$(node --version)
echo -e "${GREEN}✓ Node.js found: $NODE_VERSION${NC}"

# Install PM2
echo ""
echo "Checking PM2 installation..."
if ! command -v pm2 &> /dev/null; then
    echo "Installing PM2..."
    sudo npm install -g pm2
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ PM2 installed successfully${NC}"
    else
        echo -e "${RED}Error: Failed to install PM2${NC}"
        exit 1
    fi
else
    PM2_VERSION=$(pm2 --version)
    echo -e "${GREEN}✓ PM2 already installed: v$PM2_VERSION${NC}"
fi

MAIN_SCRIPT="$INSTALL_PATH/NextCloud-connector.py"
PYTHON_VENV="$VENV_PATH/bin/python3"

# Run configuration setup
echo ""
echo "=================================="
echo "Configuration Setup"
echo "=================================="
"$PYTHON_VENV" "$INSTALL_PATH/lib/config.py"

if [ $? -ne 0 ]; then
    echo -e "${RED}Configuration setup failed or was cancelled.${NC}"
    exit 1
fi

# Configure PM2
echo ""
echo "=================================="
echo "Configuring PM2"
echo "=================================="

# Stop existing instance if running
pm2 stop nc-connector 2>/dev/null || true
pm2 delete nc-connector 2>/dev/null || true

# Start the application with PM2 using venv Python
echo "Starting NextCloud-Connector with PM2..."
pm2 start "$MAIN_SCRIPT" --name nc-connector --interpreter "$PYTHON_VENV"

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Application started with PM2${NC}"
else
    echo -e "${RED}Error: Failed to start application with PM2${NC}"
    exit 1
fi

# Save PM2 configuration
echo "Saving PM2 configuration..."
pm2 save

# Setup PM2 startup script
echo ""
echo "Setting up PM2 to start on system boot..."
echo -e "${YELLOW}Note: This may require your password for sudo access${NC}"
pm2 startup

echo ""
echo "=================================="
echo -e "${GREEN}Installation Complete!${NC}"
echo "=================================="
echo ""
echo "Virtual environment location:"
echo "  $VENV_PATH"
echo ""
echo "To manually activate the virtual environment:"
echo "  source $VENV_PATH/bin/activate"
echo ""
echo "Useful PM2 commands:"
echo "  pm2 status              - Check application status"
echo "  pm2 logs nc-connector   - View application logs"
echo "  pm2 restart nc-connector - Restart the application"
echo "  pm2 stop nc-connector   - Stop the application"
echo "  pm2 delete nc-connector - Remove from PM2"
echo ""
echo "Configuration file location:"
"$PYTHON_VENV" -c "from platformdirs import user_config_dir; print('  ' + user_config_dir('NextCloud-connector', 'Jeanine') + '/config.ini')"
echo ""
echo "Log file location:"
"$PYTHON_VENV" -c "from platformdirs import user_log_dir; print('  ' + user_log_dir('NextCloud-connector', 'Jeanine') + '/')"