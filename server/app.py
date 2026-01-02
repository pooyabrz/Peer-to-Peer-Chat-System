from flask import Flask, request, jsonify
import redis
import json
import socket

app = Flask(__name__)

# Try Redis
try:
    r = redis.Redis(host='localhost', port=6379, decode_responses=True)
    r.ping()
    use_redis = True
except:
    use_redis = False
    peers = {}

def validate_username(username):
    return username.isalnum() and len(username) > 0

def validate_ip(ip):
    try:
        socket.inet_aton(ip)
        return True
    except:
        return False

def validate_port(port):
    try:
        p = int(port)
        return 1024 <= p <= 65535
    except:
        return False

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    if not data or 'username' not in data or 'ip' not in data or 'port' not in data:
        return jsonify({'error': 'Invalid data'}), 400
    username = data['username']
    ip = data['ip']
    port = data['port']
    if not validate_username(username) or not validate_ip(ip) or not validate_port(port):
        return jsonify({'error': 'Invalid inputs'}), 400
    if use_redis:
        if r.exists(username):
            return jsonify({'error': 'Username exists'}), 400
        r.set(username, json.dumps({'ip': ip, 'port': int(port)}))
    else:
        if username in peers:
            return jsonify({'error': 'Username exists'}), 400
        peers[username] = {'ip': ip, 'port': int(port)}
    return jsonify({'message': 'Registered'}), 201

@app.route('/peers', methods=['GET'])
def get_peers():
    if use_redis:
        keys = r.keys('*')
        peer_list = []
        for key in keys:
            data = json.loads(r.get(key))
            peer_list.append({'username': key, **data})
    else:
        peer_list = [{'username': k, **v} for k, v in peers.items()]
    return jsonify(peer_list), 200

@app.route('/peerinfo', methods=['GET'])
def peerinfo():
    username = request.args.get('username')
    if not username:
        return jsonify({'error': 'Username required'}), 400
    if use_redis:
        if r.exists(username):
            data = json.loads(r.get(username))
            return jsonify(data), 200
        else:
            return jsonify({'error': 'Peer not found'}), 404
    else:
        if username in peers:
            return jsonify(peers[username]), 200
        else:
            return jsonify({'error': 'Peer not found'}), 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)