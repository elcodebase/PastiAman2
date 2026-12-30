"""Splat3D API: video in, Gaussian splat out."""
import os

import httpx

BASE = "https://api.splat-3d.com/v1/scenes"


class SplatError(Exception):
    pass


def _headers():
    key = os.environ.get("SPLAT3D_API_KEY")
    if not key:
        raise SplatError("SPLAT3D_API_KEY belum diatur di terminal server.")
    return {"Authorization": f"Bearer {key}"}


def _data(response):
    if response.is_error:
        try:
            message = response.json()["error"]["message"]
        except (ValueError, KeyError, TypeError):
            message = "permintaan ditolak"
        raise SplatError(f"Splat3D {response.status_code}: {message}")
    return response.json()["data"]


def start_scene(file, size, content_type):
    """Create, upload, then process. Credits are charged at the last step."""
    headers = _headers()
    with httpx.Client(timeout=600) as client:
        scene = _data(client.post(BASE, headers=headers, json={
            "content_type": content_type, "file_size": size, "preset": "fast",
        }))
        upload = client.put(
            scene["upload_url"], content=iter(lambda: file.read(1024 * 1024), b""),
            headers={"Content-Type": content_type, "Content-Length": str(size)},
        )
        if upload.is_error:
            raise SplatError("Upload video gagal.")
        _data(client.post(f"{BASE}/{scene['scene_id']}/process", headers=headers))
    return scene["scene_id"]


def get_scene(scene_id):
    return _data(httpx.get(f"{BASE}/{scene_id}", headers=_headers(), timeout=30))


def download_scene(scene_id):
    """Return (bytes, format)."""
    response = httpx.get(f"{BASE}/{scene_id}/download", params={"format": "spz"},
                         headers=_headers(), timeout=300, follow_redirects=True)
    if response.is_error:
        raise SplatError("Unduhan model 3D gagal.")
    return response.content, response.headers.get("X-Splat-Format", "spz")
