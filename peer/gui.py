import tkinter as tk
from tkinter import filedialog, messagebox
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

class PeerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("P2P Chat")
        # Login frame
        self.login_frame = tk.Frame(root)
        self.login_frame.pack()
        tk.Label(self.login_frame, text="Username:").grid(row=0, column=0)
        self.username_entry = tk.Entry(self.login_frame)
        self.username_entry.grid(row=0, column=1)
        tk.Label(self.login_frame, text="IP:").grid(row=1, column=0)
        self.ip_entry = tk.Entry(self.login_frame)
        self.ip_entry.grid(row=1, column=1)
        tk.Label(self.login_frame, text="Port:").grid(row=2, column=0)
        self.port_entry = tk.Entry(self.login_frame)
        self.port_entry.grid(row=2, column=1)
        self.register_btn = tk.Button(self.login_frame, text="Register", command=self.register)
        self.register_btn.grid(row=3, column=0, columnspan=2)
        # Peer list frame
        self.peer_frame = tk.Frame(root)
        self.peer_listbox = tk.Listbox(self.peer_frame)
        self.peer_listbox.pack()
        self.refresh_btn = tk.Button(self.peer_frame, text="Refresh Peers", command=self.refresh_peers)
        self.refresh_btn.pack()
        self.connect_btn = tk.Button(self.peer_frame, text="Connect", command=self.connect_peer)
        self.connect_btn.pack()
        # Chat frame
        self.chat_frame = tk.Frame(root)
        self.chat_text = tk.Text(self.chat_frame, state='disabled')
        self.chat_text.pack()
        self.msg_entry = tk.Entry(self.chat_frame)
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.send_btn = tk.Button(self.chat_frame, text="Send", command=self.send_msg)
        self.send_btn.pack(side=tk.RIGHT)
        self.file_btn = tk.Button(self.chat_frame, text="Send File", command=self.send_file)
        self.file_btn.pack(side=tk.RIGHT)
        # Status
        self.status_label = tk.Label(root, text="Status: Not registered")
        self.status_label.pack()
        # Variables
        self.username = PEER_USERNAME
        self.ip = PEER_HOST
        self.advertise_ip = PEER_ADVERTISE_HOST
        self.port = PEER_PORT
        self.discovery = DiscoveryClient(DISCOVERY_SERVER_URL, REQUEST_TIMEOUT)
        self.tcp_server = None
        self.client_socket = None
        self.connected_peer = None
        self.tcp_thread = None
        self.client_thread = None

    def start_tcp_server(self):
        self.tcp_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp_server.bind((self.ip, self.port))
        self.tcp_server.listen(5)
        self.tcp_thread = threading.Thread(target=self.listen_connections)
        self.tcp_thread.daemon = True
        self.tcp_thread.start()

    def listen_connections(self):
        while True:
            try:
                client, addr = self.tcp_server.accept()
                threading.Thread(target=self.handle_connection, args=(client,)).start()
            except:
                break

    def handle_connection(self, client):
        try:
            data = client.recv(1024).decode('utf-8')
            if data.startswith("CONNECT_REQUEST:"):
                requester = data.split(":")[1]
                self.root.after(0, self._prompt_connection, client, requester)
        except:
            client.close()

    def _prompt_connection(self, client, requester):
        if messagebox.askyesno("Connection Request", f"Accept connection from {requester}?"):
            client.send("CONNECT_ACCEPT".encode('utf-8'))
            self.connected_peer = requester
            self.show_chat()
            threading.Thread(target=self.receive_msgs, args=(client,), daemon=True).start()
        else:
            client.send("CONNECT_REJECT".encode('utf-8'))
            client.close()

    def register(self):
        username = self.username_entry.get() or PEER_USERNAME
        ip = self.ip_entry.get() or PEER_HOST
        port_str = self.port_entry.get() or str(PEER_PORT)
        if not username:
            messagebox.showerror("Error", "Username required")
            return
        try:
            port = int(port_str)
        except:
            messagebox.showerror("Error", "Invalid port")
            return
        try:
            result = self.discovery.register(username, self.advertise_ip, port)
            if result["_status"] == 201:
                self.username = username
                self.ip = ip
                self.port = port
                self.status_label.config(text="Status: Registered")
                self.start_tcp_server()
                self.login_frame.pack_forget()
                self.peer_frame.pack()
                self.refresh_peers()
            else:
                messagebox.showerror("Error", result.get('error', 'Registration failed'))
        except Exception as e:
            messagebox.showerror("Error", f"Server unreachable: {str(e)}")

    def refresh_peers(self):
        try:
            result = self.discovery.peers()
            if result["_status"] != 200:
                raise RuntimeError(result.get("error", "Failed to fetch peers"))
            peers = result["peers"]
            self.peer_listbox.delete(0, tk.END)
            for p in peers:
                if p['username'] != self.username:
                    self.peer_listbox.insert(tk.END, f"{p['username']} - {p['ip']}:{p['port']}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to fetch peers: {str(e)}")

    def connect_peer(self):
        selection = self.peer_listbox.curselection()
        if not selection:
            return
        item = self.peer_listbox.get(selection[0])
        username = item.split(" - ")[0]
        # Get peer info
        try:
            data = self.discovery.peer_info(username)
            if data["_status"] == 200:
                ip = data['ip']
                port = data['port']
                # Connect
                self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.client_socket.connect((ip, port))
                self.client_socket.send(f"CONNECT_REQUEST:{self.username}".encode('utf-8'))
                response = self.client_socket.recv(1024).decode('utf-8')
                if response == "CONNECT_ACCEPT":
                    self.connected_peer = username
                    self.peer_frame.pack_forget()
                    self.chat_frame.pack()
                    self.client_thread = threading.Thread(target=self.receive_msgs, args=(self.client_socket,))
                    self.client_thread.daemon = True
                    self.client_thread.start()
                else:
                    messagebox.showerror("Error", "Connection rejected")
                    self.client_socket.close()
            else:
                messagebox.showerror("Error", "Peer not found")
        except Exception as e:
            messagebox.showerror("Error", f"Connection failed: {str(e)}")

    def send_msg(self):
        msg = self.msg_entry.get()
        if not msg or not self.client_socket:
            return
        if msg == "/quit":
            self.client_socket.close()
            self.chat_frame.pack_forget()
            self.peer_frame.pack()
            return
        full_msg = f"MESSAGE:{self.username}:{msg}"
        try:
            self.client_socket.send(full_msg.encode('utf-8'))
            self.display_msg(f"You: {msg}")
            self.msg_entry.delete(0, tk.END)
        except:
            messagebox.showerror("Error", "Send failed")

    def send_file(self):
        filepath = filedialog.askopenfilename()
        if not filepath or not self.client_socket:
            return
        filename = os.path.basename(filepath)
        size = os.path.getsize(filepath)
        meta = f"FILE:{filename}:{size}"
        try:
            self.client_socket.send(meta.encode('utf-8'))
            with open(filepath, 'rb') as f:
                while chunk := f.read(1024):
                    self.client_socket.send(chunk)
            self.display_msg(f"You sent file: {filename}")
        except Exception as e:
            messagebox.showerror("Error", f"File send failed: {str(e)}")

    def receive_msgs(self, sock):
        while True:
            try:
                data = sock.recv(1024)
                if not data:
                    break
                msg = data.decode('utf-8')
                if msg.startswith("MESSAGE:"):
                    _, sender, text = msg.split(":", 2)
                    self.display_msg(f"{sender}: {text}")
                elif msg.startswith("FILE:"):
                    parts = msg.split(":")
                    if len(parts) == 3:
                        filename = parts[1]
                        size = int(parts[2])
                        # Receive file
                        received = 0
                        with open(filename, 'wb') as f:
                            while received < size:
                                chunk = sock.recv(min(1024, size - received))
                                if not chunk:
                                    break
                                f.write(chunk)
                                received += len(chunk)
                        self.display_msg(f"Received file: {filename}")
                elif msg == "CONNECT_ACCEPT":
                    pass  # Already handled
                elif msg == "CONNECT_REJECT":
                    pass
            except:
                break
        self.display_msg("Peer disconnected")
        sock.close()
        self.root.after(0, self._show_peer_list)

    def _show_peer_list(self):
        self.chat_frame.pack_forget()
        self.peer_frame.pack()

    def display_msg(self, msg):
        self.root.after(0, self._display_msg, msg)

    def _display_msg(self, msg):
        self.chat_text.config(state='normal')
        self.chat_text.insert(tk.END, f"{time.strftime('%H:%M:%S')} {msg}\n")
        self.chat_text.config(state='disabled')
        self.chat_text.see(tk.END)

    def show_chat(self):
        self.root.after(0, self._show_chat)

    def _show_chat(self):
        self.peer_frame.pack_forget()
        self.chat_frame.pack()

if __name__ == "__main__":
    root = tk.Tk()
    app = PeerApp(root)

    def shutdown():
        if app.username:
            try:
                app.discovery.unregister(app.username)
            except requests.RequestException:
                pass
        if app.tcp_server:
            app.tcp_server.close()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", shutdown)
    root.mainloop()