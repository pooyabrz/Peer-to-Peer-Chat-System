from flask import Flask, request, jsonify
import redis
import json
import socket
import threading

from config import (
    HOST,
    PORT,
    REDIS_URL,
    REDIS_PREFIX,
    PEER_TTL,
    DEBUG,
)

app = Flask(__name__)

peers = {}
peers_lock = threading.RLock()

try:
    r = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    r.ping()
    use_redis = True
except redis.RedisError:
    r = None
    use_redis = False

def validate_username(username):
    if not isinstance(username, str):
        return False
    if not 3 <= len(username) <= 32:
        return False
    return username.replace("_", "").replace("-", "").isalnum()

def validate_ip(ip):
    if not isinstance(ip, str):
        return False
    try:
        socket.inet_pton(socket.AF_INET, ip)
        return True
    except (OSError, TypeError):
        pass
    if len(ip.split(".")) == 4 and all(part.isdigit() for part in ip.split(".")):
        return False
    if len(ip) > 253 or not all(
        1 <= len(part) <= 63 and part.replace("-", "").replace("_", "").isalnum()
        for part in ip.split(".")
    ):
        return False
    return True

def validate_port(port):
    try:
        p = int(port)
        return 1024 <= p <= 65535
    except (TypeError, ValueError):
        return False


@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'ok',
        'registry': 'redis' if use_redis else 'memory',
    }), 200

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json(silent=True)
    if not data or 'username' not in data or 'ip' not in data or 'port' not in data:
        return jsonify({'error': 'Invalid data'}), 400
    username = data['username']
    ip = data['ip']
    port = data['port']
    if not validate_username(username) or not validate_ip(ip) or not validate_port(port):
        return jsonify({'error': 'Invalid inputs'}), 400
    if use_redis:
        key = f"{REDIS_PREFIX}{username}"
        if r.exists(key):
            return jsonify({'error': 'Username exists'}), 409
        r.set(key, json.dumps({'ip': ip, 'port': int(port)}), ex=PEER_TTL)
    else:
        with peers_lock:
            if username in peers:
                return jsonify({'error': 'Username exists'}), 409
            peers[username] = {'ip': ip, 'port': int(port)}
    return jsonify({'message': 'Registered'}), 201


@app.route('/unregister', methods=['POST'])
def unregister():
    data = request.get_json(silent=True)
    username = data.get('username') if data else None
    if not validate_username(username):
        return jsonify({'error': 'Invalid username'}), 400
    if use_redis:
        r.delete(f"{REDIS_PREFIX}{username}")
    else:
        with peers_lock:
            peers.pop(username, None)
    return jsonify({'message': 'Unregistered'}), 200

@app.route('/peers', methods=['GET'])
def get_peers():
    if use_redis:
        keys = r.keys(f"{REDIS_PREFIX}*")
        peer_list = []
        for key in keys:
            data = json.loads(r.get(key))
            peer_list.append({'username': key[len(REDIS_PREFIX):], **data})
    else:
        with peers_lock:
            peer_list = [{'username': k, **v} for k, v in peers.items()]
    return jsonify(peer_list), 200

@app.route('/peerinfo', methods=['GET'])
def peerinfo():
    username = request.args.get('username')
    if not username:
        return jsonify({'error': 'Username required'}), 400
    if use_redis:
        key = f"{REDIS_PREFIX}{username}"
        if r.exists(key):
            data = json.loads(r.get(key))
            return jsonify(data), 200
        else:
            return jsonify({'error': 'Peer not found'}), 404
    else:
        with peers_lock:
            if username in peers:
                return jsonify(peers[username]), 200
            return jsonify({'error': 'Peer not found'}), 404

if __name__ == '__main__':
    app.run(host=HOST, port=PORT, debug=DEBUG)