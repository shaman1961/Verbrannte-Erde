import json
import os
import threading
from typing import Optional, Callable, Dict, List
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

SECRET = "VerbrannteErde2026SecretKey"
URL = "http://127.0.0.1:5443"

class NetworkClient:
    """Клиент для взаимодействия с сервером игры по REST API."""
    def __init__(self, server_url: str = URL, secret_code: str = SECRET):
        self.server_url = server_url.rstrip('/')
        self.secret_code = secret_code
        self.player_id: Optional[str] = None
        self.game_id: Optional[str] = None

        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'User-Agent': 'VerbrannteErde/1.0'
        })

        self._poll_thread: Optional[threading.Thread] = None
        self._poll_stop = threading.Event()
        self.load_player_session()

    def _req(self, method: str, endpoint: str, **kwargs) -> Optional[requests.Response]:
        url = f"{self.server_url}{endpoint}"
        if 'json' in kwargs and kwargs['json']:
            kwargs['json']['secret_code'] = self.secret_code
        kwargs.setdefault('timeout', 10)

        try:
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            return response
        except Exception:
            print(f"❌ Request error: {e}")
            return None

    def register(self, name: str) -> Optional[str]:
        if not name or not name.strip():
            return None
        name = name.strip()
        response = self._req('POST', '/api/player/register', json={"name": name})
        if not response:
            return None
        data = response.json()
        self.player_id = data.get('player_id')
        if self.player_id:
            self.save_player_session()
        return self.player_id

    def create_game(self, year: int = 1938, turn_time: int = 180) -> Optional[str]:
        if not self.player_id:
            return None
        response = self._req('POST', '/api/game/create', json={
            "year": year,
            "host_player_id": self.player_id,
            "turn_time": turn_time
        })
        if not response:
            return None
        data = response.json()
        self.game_id = data.get('game_id')
        return self.game_id

    def join_game(self, game_id: str, country: str) -> bool:
        if not self.player_id:
            return False
        response = self._req('POST', f'/api/game/{game_id}/join', json={
            "player_id": self.player_id,
            "country": country
        })
        if not response:
            return False
        self.game_id = game_id
        return True

    def enable_bots(self) -> bool:
        if not self.game_id or not self.player_id:
            return False
        response = self._req('POST', f'/api/game/{self.game_id}/enable_bots', json={
            "player_id": self.player_id
        })
        if not response:
            return False
        return response.json().get('success', False)

    def leave_game(self) -> bool:
        if not self.game_id or not self.player_id:
            return True
        self._req('POST', f'/api/game/{self.game_id}/leave', json={
            "player_id": self.player_id
        })
        self.game_id = None
        return True

    def get_game_state(self) -> Dict:
        if not self.game_id:
            return {}
        response = self._req('GET', f'/api/game/{self.game_id}/state')
        return response.json() if response else {}

    def get_games_list(self) -> List:
        response = self._req('GET', '/api/games/list')
        return response.json().get('games', []) if response else []

    def send_action(self, action_type: str, **kwargs) -> Dict:
        if not self.game_id or not self.player_id:
            return {"error": "Not connected"}
        payload = {"player_id": self.player_id, "action_type": action_type, **kwargs}
        response = self._req('POST', f'/api/game/{self.game_id}/action', json=payload)
        return response.json() if response else {"error": "Request failed"}

    def end_turn(self) -> Dict:
        if not self.game_id or not self.player_id:
            return {"error": "Not connected"}
        response = self._req('POST', f'/api/game/{self.game_id}/end_turn', json={
            "player_id": self.player_id
        })
        return response.json() if response else {"error": "Request failed"}

    def close(self):
        self.game_id = None
        self._poll_stop.set()
        if self._poll_thread and self._poll_thread.is_alive():
            self._poll_thread.join(timeout=2.0)
        self.session.close()

    def save_player_session(self, filename: str = "player_config.json") -> bool:
        if not self.player_id:
            return False
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump({'player_id': self.player_id}, f, ensure_ascii=False)
            return True
        except Exception:
            return False

    def load_player_session(self, filename: str = "player_config.json") -> bool:
        if os.path.exists(filename):
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self.player_id = data.get('player_id')
                return self.player_id is not None
            except Exception:
                pass
        return False