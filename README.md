# P2P Chat System

## Overview

This is a Peer-to-Peer chat system with a STUN-like server for peer discovery and direct TCP connections for messaging.

## Features

- Peer registration and discovery via HTTP server
- Direct TCP chat between peers
- File transfer
- GUI (Tkinter) and console interfaces
- Docker support with Redis caching

## Setup

### Local Setup

1. Install Python 3.10+
2. Install Redis locally (optional, falls back to in-memory)
3. Install dependencies:
   ```
   cd server
   pip install -r requirements.txt
   cd ../peer
   pip install -r requirements.txt
   ```
4. Run server:
   ```
   cd server
   python app.py
   ```
5. Run peers (in separate terminals):
   ```
   cd peer
   python gui.py  # for GUI
   python peer.py  # for console
   ```
   Note: For testing multiple peers on the same machine, use different ports (e.g., 6000, 6001).

### Docker Setup

1. Install Docker and Docker Compose
2. Build and run:
   ```
   docker-compose up --build
   ```
3. Access peers via containers (console mode)

## Usage

- Register with unique username
- List and connect to peers
- Chat with /quit to exit
- Send files with /file <path> (console) or button (GUI)

## Testing

- Run server
- Run two peers
- Register, connect, chat, send file