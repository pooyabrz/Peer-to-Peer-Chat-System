import os


DISCOVERY_SERVER_URL = os.getenv(
    "DISCOVERY_SERVER_URL",
    "http://127.0.0.1:5000",
).rstrip("/")
PEER_USERNAME = os.getenv("PEER_USERNAME")
PEER_HOST = os.getenv("PEER_HOST", "127.0.0.1")
PEER_ADVERTISE_HOST = os.getenv("PEER_ADVERTISE_HOST", PEER_HOST)
PEER_PORT = int(os.getenv("PEER_PORT", "6000"))
DOWNLOAD_DIR = os.getenv("DOWNLOAD_DIR", "downloads")
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "5"))
HEARTBEAT_INTERVAL = int(os.getenv("HEARTBEAT_INTERVAL", "30"))
