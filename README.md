# NextCloud-connector

A Python-based tool for automatically synchronizing files between a NextCloud instance and your Raspberry Pi or other *nix systems. This tool provides flexible sync modes including download-only, upload-only, and bidirectional synchronization with automatic cleanup of obsolete files.

## Features

- **Automatic File Synchronization**: Continuously sync files between NextCloud and local directories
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

- Python 3.7+ (minimum version will be set based on your installed Python during installation)
- NextCloud instance with valid credentials
- App password (recommended for NextCloud authentication)
- Node.js and npm (for PM2 process manager - automatically installed by install.sh)

## Dependencies

This project depends on the following Python packages (minimum versions will be set based on your installation):

- `nc_py_api` - NextCloud Python API client ([GitHub](https://github.com/cloud-py-api/nc_py_api))
- `platformdirs` - Platform-specific directory paths
- `apscheduler` - Background task scheduling

**Note:** The install.sh script will automatically detect your installed versions and create a `requirements.txt` file with the appropriate minimum version requirements. This ensures compatibility with your system.

To see the exact versions required after installation, check the generated `requirements.txt` file in the project directory.

## Installation

### Automated Installation (Recommended)

1. Install or Update git and pip on *nix systems:
```bash
sudo apt update && sudo apt grade
sudo apt install git python3-pip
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
chmod +x install.sh
./install.sh
```

The installation script will:
- Check for Python 3 and pip
- Install all Python dependencies
- Generate `requirements.txt` with your installed versions
- Update README with version requirements
- Install Node.js and PM2 (if not already installed)
- Run the configuration setup wizard
- Configure PM2 to manage the application
- Set up automatic startup on system boot

### Manual Installation

1. Install or Update git and pip on *nix systems:
```bash
sudo apt update && sudo apt grade
sudo apt install git python3-pip
```
For windows install Python3 and git manually. See their websites for instructions.
For os x, I recommend downloading the newest version of Python 3. 

2. Clone the repository:
```bash
git clone https://codeberg.org/Jeanine/NextCloud-connector.git
cd NextCloud-connector
```

3. Install Python dependencies:
```bash
pip install nc_py_api platformdirs apscheduler
```

4. Install Node.js and PM2 (for production deployment):
```bash
# Install Node.js (if not already installed)
# On Debian/Ubuntu/Raspberry Pi OS:
curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
sudo apt-get install -y nodejs

# Install PM2 globally
sudo npm install -g pm2
```

5. Run the initial setup:
```bash
python lib/config.py
```

Or run the main program, which will prompt for setup if no configuration exists:
```bash
python NextCloud-connector.py
```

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

[NextCloud]
url = https://your-nextcloud-instance.com
username = your-username
password = your-app-password

[folder:/path/to/local/folder]
local_dir = /path/to/local/folder
remote_dir = /path/on/nextcloud
operation_mode = syncdown

[Sync]
intervall = 5
lastsync = 01.01.2024 12:00:00

[LocalCleanUp]
mode = archive
retentiondays = 10

[Debug]
log_level = ERROR
```

## Usage

### Running the Connector

**Standalone mode:**
```bash
python NextCloud-connector.py
```

**With PM2 (recommended for production):**

If you used the automated installation script, the application is already running with PM2. Otherwise:

```bash
pm2 start NextCloud-connector.py --name nc-connector --interpreter python3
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
├── requirements.txt           # Python package requirements (auto-generated)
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