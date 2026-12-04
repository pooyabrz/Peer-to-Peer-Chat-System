import socket
import threading
import requests
import json
import os
import time
from config import (
    DISCOVERY_SERVER_URL,
    PEER_HOST,
    PEER_ADVERTISE_HOST,
    PEER_PORT,
    PEER_USERNAME,
    REQUEST_TIMEOUT,
)
from core.discovery import DiscoveryClient

class Peer:
    def __init__(self):
        self.username = PEER_USERNAME or input("Enter username: ")
        self.ip = PEER_HOST
        self.advertise_ip = PEER_ADVERTISE_HOST
        self.port = PEER_PORT
        self.discovery = DiscoveryClient(DISCOVERY_SERVER_URL, REQUEST_TIMEOUT)
        self.tcp_server = None
        self.client_socket = None
        self.connected_peer = None
        self.register()
        self.start_tcp_server()

    def register(self):
        try:
            result = self.discovery.register(self.username, self.advertise_ip, self.port)
        except requests.RequestException as exc:
            print("Discovery server unreachable:", exc)
            raise SystemExit(1)
        if result["_status"] != 201:
            print("Registration failed:", result.get("error", "Unknown error"))
            raise SystemExit(1)
        print("Registered")

    def start_tcp_server(self):
        self.tcp_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp_server.bind((self.ip, self.port))
        self.tcp_server.listen(5)
        threading.Thread(target=self.listen_connections, daemon=True).start()

    def listen_connections(self):
        while True:
            client, addr = self.tcp_server.accept()
            threading.Thread(target=self.handle_connection, args=(client,), daemon=True).start()

    def handle_connection(self, client):
        data = client.recv(1024).decode('utf-8')
        if data.startswith("CONNECT_REQUEST:"):
            requester = data.split(":")[1]
            accept = input(f"Accept connection from {requester}? (y/n): ").lower() == 'y'
            if accept:
                client.send("CONNECT_ACCEPT".encode('utf-8'))
                self.connected_peer = requester
                threading.Thread(target=self.chat_loop, args=(client,), daemon=True).start()
            else:
                client.send("CONNECT_REJECT".encode('utf-8'))
                client.close()

    def main_loop(self):
        while True:
            print("1. List peers")
            print("2. Connect to peer")
            print("3. Exit")
            choice = input("Choice: ")
            if choice == "1":
                self.list_peers()
            elif choice == "2":
                self.connect_peer()
            elif choice == "3":
                break

    def list_peers(self):
        try:
            peers = self.discovery.peers()
        except requests.RequestException as exc:
            print("Failed to fetch peers:", exc)
            return
        if peers.get("_status") != 200:
            print("Failed to fetch peers:", peers.get("error", "Unknown error"))
            return
        peer_list = peers.get("peers", [])
        for p in peer_list:
            if p['username'] != self.username:
                print(f"{p['username']} - {p['ip']}:{p['port']}")

    def connect_peer(self):
        username = input("Enter peer username: ")
        try:
            data = self.discovery.peer_info(username)
        except requests.RequestException:
            print("Discovery server unreachable")
            return
        if data.get("_status") != 200:
            print("Peer not found")
            return
        ip = data['ip']
        port = data['port']
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.client_socket.connect((ip, port))
        self.client_socket.send(f"CONNECT_REQUEST:{self.username}".encode('utf-8'))
        response = self.client_socket.recv(1024).decode('utf-8')
        if response == "CONNECT_ACCEPT":
            self.connected_peer = username
            self.chat_loop(self.client_socket)
        else:
            print("Connection rejected")
            self.client_socket.close()

    def chat_loop(self, sock):
        threading.Thread(target=self.receive_msgs, args=(sock,), daemon=True).start()
        while True:
            msg = input("Message (/quit to exit, /file <path> to send file): ")
            if msg == "/quit":
                sock.close()
                break
            elif msg.startswith("/file "):
                filepath = msg[6:]
                self.send_file(sock, filepath)
            else:
                full_msg = f"MESSAGE:{self.username}:{msg}"
                sock.send(full_msg.encode('utf-8'))

    def send_file(self, sock, filepath):
        if not os.path.exists(filepath):
            print("File not found")
            return
        filename = os.path.basename(filepath)
        size = os.path.getsize(filepath)
        meta = f"FILE:{filename}:{size}"
        sock.send(meta.encode('utf-8'))
        with open(filepath, 'rb') as f:
            while chunk := f.read(1024):
                sock.send(chunk)
        print(f"Sent file: {filename}")

    def receive_msgs(self, sock):
        while True:
            try:
                data = sock.recv(1024)
                if not data:
                    break
                msg = data.decode('utf-8')
                if msg.startswith("MESSAGE:"):
                    _, sender, text = msg.split(":", 2)
                    print(f"{time.strftime('%H:%M:%S')} {sender}: {text}")
                elif msg.startswith("FILE:"):
                    parts = msg.split(":")
                    filename = parts[1]
                    size = int(parts[2])
                    received = 0
                    with open(filename, 'wb') as f:
                        while received < size:
                            chunk = sock.recv(min(1024, size - received))
                            f.write(chunk)
                            received += len(chunk)
                    print(f"Received file: {filename}")
            except:
                break
        print("Peer disconnected")

if __name__ == "__main__":
    peer = Peer()
    try:
        peer.main_loop()
    finally:
        try:
            peer.discovery.unregister(peer.username)
        except requests.RequestException:
            pass