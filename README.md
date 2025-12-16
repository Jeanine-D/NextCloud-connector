# NextCloud-connector

A Python-based tool for automatically synchronizing files between a NextCloud instance and your Raspberry Pi or other *nix systems. This tool provides flexible sync modes including download-only, upload-only, and bidirectional synchronization with automatic cleanup of obsolete files.

As of now the NextCloud-Connector has officially reachted Beta status!
I did quite some testing, but won't quarantee that everything works flawles just yet. 
As the NextCloud-Connector is still in Beta, keep a backup of all files in a different folder, especially if you're using SyncDown or SyncUp!

If you encounter any problems, open a issue please. 

## Features

- **Automatic File Synchronization**: Continuously sync files between NextCloud and local directories
- **Multiple folder support**: You can configure an unlimited number of folders to sync. Each folder can have different settings.
- **Multiple Sync Modes**: 
  - Upload: Upload files not found on NextCloud
  - Download: Download files not found locally
  - SyncUp: Sync from local to NextCloud with cleanup
  - SyncDown: Sync from NextCloud to local with cleanup
  - Sync: Full bidirectional synchronization
- **Smart Cleanup**: 
  - Archive mode: Move obsolete files to archive folder with configurable retention period
  - Delete mode: Immediately delete obsolete files
- **Scheduled Execution**: Configurable sync intervals using background scheduler
- **Comprehensive Logging**: Custom logging with file rotation and multiple log levels (TRACE, DEBUG, INFO, WARNING, ERROR, CRITICAL)
- **Interactive Setup**: User-friendly configuration wizard
- **PM2 Compatible**: Designed to work with PM2 process manager for production deployments

## Requirements

- Python 3.14+ with venv support
- NextCloud instance with valid credentials
- App password (recommended for NextCloud authentication)
- Node.js and npm (for PM2 process manager - automatically installed by install.sh), if you want to run it automatically at startup.
  You may also use alternative methods like cron to run the NextClouc-connector.

## Dependencies

This project depends on the following Python packages:

- `nc_py_api>=0.23.0` - NextCloud Python API client ([GitHub](https://github.com/cloud-py-api/nc_py_api))
- `platformdirs>=4.5.0` - Platform-specific directory paths
- `apscheduler>=3.11.1` - Background task scheduling
- `urllib3-future>=2.14.908` - HTTP library with HTTP/2 support
- `signals>=0.0.2` - Signal handling utilities

Dependencies are managed via `requirements.txt`. The versions listed above are installed by the automated installer.

## Installation

### Automated Installation (Recommended)

1. Install or Update git and pip on *nix systems:
```bash
sudo apt update && sudo apt upgrade
sudo apt install git python3-pip python3-venv
```
For windows install Python3 and git manually. See their websites for instructions.
For os x, I recommend downloading the newest version of Python 3. 

2. Clone the repository:
```bash
git clone https://codeberg.org/Jeanine/NextCloud-connector.git
cd NextCloud-connector
```

3. Make the installation script executable and run it:
```bash
chmod +x install/install.sh
sudo .install/install.sh
```

The installation script will:
- Check for Python 3.14+ and pip
- Create a Python virtual environment
- Install all Python dependencies from requirements.txt
- Install Node.js and PM2 (if not already installed)
- Run the configuration setup wizard
- Configure PM2 to manage the application with the venv Python
- Set up automatic startup on system boot

### Manual Installation

1. Install or Update git and pip on *nix systems:
```bash
sudo apt update && sudo apt upgrade
sudo apt install git python3-pip python3-venv
```
For windows install Python3 and git manually. See their websites for instructions.
For os x, I recommend downloading the newest version of Python 3. 

2. Clone the repository:
```bash
git clone https://codeberg.org/Jeanine/NextCloud-connector.git
cd NextCloud-connector
```

3. Create and activate a virtual environment:
```bash
python3 -m venv nc-connector
source nc-connector/bin/activate  # On Windows: nc-connector\Scripts\activate
```

4. Upgrade pip and install Python dependencies:
```bash
pip install --upgrade pip
pip install -r install/requirements.txt
```

5. Install Node.js and PM2 (for process monitoring/startup):
```bash
# Install Node.js (if not already installed)
# On Debian/Ubuntu/Raspberry Pi OS:
curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
sudo apt-get install -y nodejs

# Install PM2 globally
sudo npm install -g pm2
```

6. Run the initial setup (with venv activated):
```bash
python lib/config.py
```

Or run the main program, which will prompt for setup if no configuration exists:
```bash
python NextCloud-connector.py
```

**Note:** Remember to activate the virtual environment (`source nc-connector/bin/activate`) before running the application manually.

## Configuration

### Initial Setup

The setup wizard will guide you through configuring:

1. **NextCloud Connection**:
   - NextCloud URL (must use HTTPS)
   - Username
   - App Password (recommended - see NextCloud documentation)

2. **Folder Mappings**:
   - Local directory path (absolute or relative to home)
   - Remote NextCloud directory path
   - Sync operation mode
   - if necessary cleanup mode and number of retention_days
   - Multiple folder pairs can be configured

3. **Sync Settings**:
   - Sync interval in minutes

4. **Cleanup Mode**:
   - **Archive** (recommended): Files are moved to an archive folder and deleted after a retention period (default: 10 days)
   - **Delete**: Files are immediately deleted when no longer on the master system

### Configuration File Location

The configuration file is automatically stored in the platform-specific config directory:
- Linux: `~/.config/NextCloud-connector/config.ini`
- macOS: `~/Library/Application Support/NextCloud-connector/config.ini`
- Windows: `%APPDATA%\YOUR_USER\NextCloud-connector\config.ini`

### Manual Configuration

You can manually edit `config.ini`:

```ini
[General]
version = 1.0

[Sync]
intervall = 5
lastsync = 12.12.2025 01:09:36

[NextCloud]
url = https://your-nextcloud-instance.com
username = your-username
password = your-app-password

[folder:PotD]
local_dir = Programing/PotD
remote_dir = PotD
operation_mode = SyncUp
cleanup_mode = archive
retention_days = 10
```

## Usage

### Running the Connector

**Standalone mode (with venv activated):**
```bash
source nc-connector/bin/activate  # Activate venv first
python NextCloud-connector.py
```

**With PM2 (recommended for production):**

If you used the automated installation script, the application is already running with PM2 using the venv. Otherwise:

```bash
pm2 start NextCloud-connector.py --name nc-connector --interpreter ./nc-connector/bin/python3
pm2 save
pm2 startup
```

The program will:
1. Load configuration
2. Initialize NextCloud connection
3. Start background scheduler
4. Begin syncing at configured intervals

### Managing with PM2

**Check status:**
```bash
pm2 status
```

**View logs:**
```bash
pm2 logs nc-connector
```

**Restart the connector:**
```bash
pm2 restart nc-connector
```

**Stop the connector:**
```bash
pm2 stop nc-connector
```

**Remove from PM2:**
```bash
pm2 delete nc-connector
```

### Stopping the Connector

- **Interactive mode**: Press `Ctrl+C`
- **PM2 mode**: `pm2 stop nc-connector`

The program will gracefully shut down and log the stop event.

## Logging

Logs are stored in platform-specific log directories:
- Linux: `~/.local/share/NextCloud-connector/`
- macOS: `~/Library/Logs/NextCloud-connector/`
- Windows: `%APPDATA%\YOUR_USER\NextCloud-connector\Logs\`

Log files:
- Automatically rotate when reaching 100MB
- Keep up to 10 backup files
- New log file created on each startup
- Configurable log levels in `config.ini`

Available log levels:
- `TRACE` (5): Most detailed
- `DEBUG` (10)
- `INFO` (20)
- `WARNING` (30)
- `ERROR` (40): Default
- `CRITICAL` (50)

## Project Structure

```
NextCloud-connector/
├── NextCloud-connector.py     # Main application entry point
├── install.sh                 # Automated installation script
├── requirements.txt           # Python package requirements
├── nc-connector/              # Python virtual environment (created by install.sh)
├── lib/
│   ├── config.py              # Configuration management
│   └── logger.py              # Custom logging implementation
└── README.md                  # This file
```

## Current Limitations

- This is a personal project with features implemented as needed
- Currently, only `syncdown` mode is fully implemented in the main script
- Custom log paths are not yet supported (uses platform defaults)
- Home directory syncing requires full absolute path

## Contributing

Contributions are welcome! This is a personal project, but pull requests and suggestions are appreciated.

## License

Please see the project repository for license information: https://codeberg.org/Jeanine/NextCloud-connector

## Author

Jeanine Dürst

## Version

Current version: 0.1