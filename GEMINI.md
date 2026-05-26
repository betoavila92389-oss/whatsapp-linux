# GEMINI Project: whatsapp-linux

## Project Overview

This project is a desktop client for WhatsApp Web, designed for Debian-based Linux systems. It acts as a wrapper around the official WhatsApp Web interface, providing a standalone application experience.

The application is built using Python and the PyQt6 framework, with the `PyQt6-WebEngine` component used to render the web content. It features a persistent session, system tray integration, and native desktop notifications.

## Key Technologies

-   **Language:** Python 3
-   **GUI Framework:** PyQt6
-   **Web Engine:** PyQt6-WebEngine
-   **Packaging:** Debian (`.deb`)

## Building and Running

### 1. Prerequisites

Before running or building the project, you need to install the necessary system dependencies. These are required for PyQt6 and the packaging script to function correctly.

```bash
sudo apt update
sudo apt install python3 python3-pyqt6 python3-pyqt6.qtwebengine libnotify-bin
```

### 2. Running from Source

To run the application directly from the source code for development or testing:

1.  **Navigate to the project directory:**
    ```bash
    cd /home/betodebian/Documentos/Proyectos/whatsapp-linux
    ```

2.  **Execute the main script:**
    ```bash
    python3 src/main.py
    ```

### 3. Building the .deb Package

The project includes a script to build a `.deb` package for easy installation on Debian-based systems (like Debian, Ubuntu, Linux Mint).

1.  **Make the build script executable:**
    ```bash
    chmod +x build_deb.sh
    ```

2.  **Run the script:**
    ```bash
    ./build_deb.sh
    ```

This will generate a `whatsapp-linux.deb` file in the project root. You can then install it using your system's package manager, for example:

```bash
sudo dpk -i whatsapp-linux.deb
# Or using apt to handle dependencies
sudo apt install ./whatsapp-linux.deb
```

## Development Conventions

-   **Session Data:** The application stores user session data (cookies, cache) in `~/.config/whatsapp-linux-data/` to maintain a persistent login.
-   **Single Instance:** The application is designed to run as a single instance. Attempting to launch it a second time will bring the existing window to the foreground.
-   **External Links:** Links that do not point to `whatsapp.com` or `whatsapp.net` are automatically opened in the system's default web browser.
-   **Icon:** The application icon is located at `assets/icon.png`. The build script places it in `/usr/share/pixmaps/` for system-wide access.
