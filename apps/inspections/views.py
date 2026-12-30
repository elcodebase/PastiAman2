import logging
import os
from io import BytesIO

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from PIL import Image

from integrations.gemini import analyze_item

logger = logging.getLogger(__name__)

MAX_FILES = 4
MAX_BYTES = 5 * 1024 * 1024
FORMATS = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}


def _read_images(files):
    if not 1 <= len(files) <= MAX_FILES:
        raise ValueError(f"Pilih 1 sampai {MAX_FILES} foto.")
    images = []
    for file in files:
        if file.size > MAX_BYTES:
            raise ValueError("Ukuran tiap foto maksimal 5 MB.")
        data = file.read()
        try:
            with Image.open(BytesIO(data)) as image:
                mime = FORMATS[image.format]
                image.verify()
        except Exception:
            raise ValueError("Gunakan foto JPG, PNG, atau WEBP.")
        images.append((data, mime))
    return images


@login_required
def demo(request):
    context = {}
    if request.method == "POST":
        try:
            images = _read_images(request.FILES.getlist("photos"))
            if not os.environ.get("GEMINI_API_KEY"):
                raise ValueError("GEMINI_API_KEY belum diatur di terminal server.")
            context = analyze_item(images, request.POST.get("notes", "")[:500])
        except ValueError as error:
            context["error"] = str(error)
        except Exception:
            logger.exception("Gemini analysis failed")
            context["error"] = "Analisis gagal. Lihat terminal server, lalu coba lagi."
    return render(request, "inspections/demo.html", context)
