"""Run against local demo stack after docker compose up --build -d."""
import json, time, urllib.request
BASE = 'http://127.0.0.1:5173/api'
def request(path, data=None, token=None):
    headers = {'Content-Type': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer '+token
    with urllib.request.urlopen(
        urllib.request.Request(
            BASE+path,
            data=json.dumps(data).encode() if data is not None else None,
            headers=headers
        ),
        timeout=15
    ) as r:
        return json.load(r)
for i in range(30):
    try:
        health = request('/health')
        break
    except OSError:
        time.sleep(2)
else: raise SystemExit('Stack did not become healthy')
assert health['status'] == 'ok'
for email, password, role in [
    ('citizen1@jansahayak.com', 'citizen1', 'citizen'),
    ('officer1@jansahayak.com', 'officer1', 'officer'),
    ('admin@jansahayak.com', 'admin123', 'admin')
]:
    result = request('/auth/login', {'email': email, 'password': password})
    assert result['user']['role'] == role
    token = result['token']
    if role == 'citizen':
        assert isinstance(request('/wallet', token=token), list)
        assert isinstance(request('/applications/my', token=token), list)
    if role == 'officer':
        assert isinstance(request('/officer/applications', token=token), list)
    if role == 'admin':
        assert isinstance(request('/admin/users', token=token), list)
print(
    'Health, reverse proxy, demo sign-ins and role endpoints passed. AI configured:',
    health.get('aiConfigured')
)
