"""Byte-range HTTP 206 streaming view for smooth HTML5 video playback in local development."""
import mimetypes
import os
import re

from django.conf import settings
from django.http import FileResponse, Http404, StreamingHttpResponse
from django.utils._os import safe_join

RANGE_RE = re.compile(r"bytes=(\d*)-(\d*)")


def _file_iterator(path: str, offset: int, length: int, chunk_size: int = 65536):
    with open(path, "rb") as f:
        f.seek(offset)
        remaining = length
        while remaining > 0:
            data = f.read(min(chunk_size, remaining))
            if not data:
                break
            remaining -= len(data)
            yield data


def serve_media_video(request, path: str):
    """Serve local video files with proper Accept-Ranges / 206 Partial Content support."""
    try:
        full_path = safe_join(str(settings.MEDIA_ROOT), path)
    except ValueError:
        raise Http404("Invalid media path.")

    if not os.path.isfile(full_path):
        raise Http404("Video not found.")

    file_size = os.path.getsize(full_path)
    content_type, _ = mimetypes.guess_type(full_path)
    content_type = content_type or "video/mp4"
    range_header = request.META.get("HTTP_RANGE", "").strip()

    if range_header:
        match = RANGE_RE.match(range_header)
        if match:
            start_str, end_str = match.groups()
            start = int(start_str) if start_str else 0
            end = int(end_str) if end_str else file_size - 1
            if start >= file_size:
                resp = StreamingHttpResponse(status=416)
                resp["Content-Range"] = f"bytes */{file_size}"
                return resp
            end = min(end, file_size - 1)
            length = end - start + 1
            resp = StreamingHttpResponse(
                _file_iterator(full_path, start, length),
                status=206,
                content_type=content_type,
            )
            resp["Content-Length"] = str(length)
            resp["Content-Range"] = f"bytes {start}-{end}/{file_size}"
            resp["Accept-Ranges"] = "bytes"
            resp["Cache-Control"] = "public, max-age=3600"
            return resp

    resp = FileResponse(open(full_path, "rb"), content_type=content_type)
    resp["Content-Length"] = str(file_size)
    resp["Accept-Ranges"] = "bytes"
    resp["Cache-Control"] = "public, max-age=3600"
    return resp
