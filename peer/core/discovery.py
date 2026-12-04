import requests


class DiscoveryClient:
    def __init__(self, base_url: str, timeout: float = 5.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def register(self, username: str, ip: str, port: int) -> dict:
        response = requests.post(
            f"{self.base_url}/register",
            json={"username": username, "ip": ip, "port": port},
            timeout=self.timeout,
        )
        return self._json_result(response)

    def unregister(self, username: str) -> dict:
        response = requests.post(
            f"{self.base_url}/unregister",
            json={"username": username},
            timeout=self.timeout,
        )
        return self._json_result(response)

    def peers(self) -> dict:
        response = requests.get(f"{self.base_url}/peers", timeout=self.timeout)
        return self._json_result(response)

    def peer_info(self, username: str) -> dict:
        response = requests.get(
            f"{self.base_url}/peerinfo",
            params={"username": username},
            timeout=self.timeout,
        )
        return self._json_result(response)

    def _json_result(self, response: requests.Response) -> dict:
        try:
            payload = response.json()
        except requests.exceptions.JSONDecodeError:
            payload = {"error": "Invalid server response"}
        if isinstance(payload, list):
            return {"peers": payload, "_status": response.status_code}
        payload["_status"] = response.status_code
        return payload
