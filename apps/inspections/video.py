"""Video to 3D views. The API key stays on the server."""
import logging

import httpx
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from integrations.splat3d import SplatError, download_scene, get_scene, start_scene

logger = logging.getLogger(__name__)

MAX_BYTES = 500 * 1024 * 1024
TYPES = {"video/mp4", "video/quicktime", "video/webm"}
FORMATS = {"spz", "sog", "ply"}


@login_required
@require_POST
def upload_video(request):
    video = request.FILES.get("video")
    if not video or video.content_type not in TYPES or video.size > MAX_BYTES:
        messages.error(request, "Pilih video MP4, MOV, atau WEBM, maksimal 500 MB.")
        return redirect("demo")
    try:
        request.session["scene_id"] = start_scene(video, video.size, video.content_type)
    except SplatError as error:
        messages.error(request, str(error))
    except httpx.HTTPError:
        logger.exception("Splat3D upload failed")
        messages.error(request, "Koneksi ke Splat3D gagal. Cek dashboard sebelum mencoba lagi.")
    return redirect("demo")


def _own_scene(request):
    scene_id = request.session.get("scene_id")
    if not scene_id:
        raise Http404
    return scene_id


@login_required
def video_status(request):
    try:
        scene = get_scene(_own_scene(request))
    except (SplatError, httpx.HTTPError) as error:
        return JsonResponse({"error": str(error)}, status=502)
    keys = ("status", "processing_pct", "processing_error")
    return JsonResponse({key: scene.get(key) for key in keys})


@login_required
def video_file(request):
    try:
        content, kind = download_scene(_own_scene(request))
    except (SplatError, httpx.HTTPError):
        return HttpResponse("Unduhan gagal.", status=502)
    kind = kind if kind in FORMATS else "spz"
    response = HttpResponse(content, content_type="application/octet-stream")
    response["X-Splat-Format"] = kind
    response["Content-Disposition"] = f'attachment; filename="scene.{kind}"'
    return response
