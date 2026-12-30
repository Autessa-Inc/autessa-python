# Copyright 2026 Autessa, Inc.
# SPDX-License-Identifier: Apache-2.0
"""The webinar on your own page.

The embed covers registration, the waiting room, the live room with chat, and the
replay, in an iframe that sizes itself. It works in any page or framework; a custom
domain is simply the domain of the page you put it on. Only the sites the host
allowed (``Webinars.set_links(embed=...)``) can show it.
"""

from __future__ import annotations

import math
import re
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

__all__ = ["WebinarView", "embed_snippet"]

#: The first screen: the registration form, the room (watch), or the replay. None for the host's choice.
WebinarView = Literal["register", "watch", "replay"]

_MIN_HEIGHT = 320
_MAX_HEIGHT = 4000
_RESIZE = "autessa-webinar:resize"
_PATH = re.compile(r"/embed/webinar/[A-Za-z0-9_-]{16,64}")
_HOST = re.compile(r"[a-z0-9.-]+")
_NOT_A_LINK = "embed_url must be the webinar's embed link (Webinar.embed_url)."
_NOT_HTTPS = "embed_url must be the webinar's https embed link (Webinar.embed_url)."


def _src(embed_url: str, view: str | None) -> tuple[str, str, str]:
    """The checked embed address with the first screen chosen, its origin, and the webinar's embed id."""
    if not isinstance(embed_url, str):
        raise ValueError(_NOT_A_LINK)
    try:
        parts = urlsplit(embed_url.strip())
        host = (parts.hostname or "").lower()
        port = parts.port
    except ValueError:
        raise ValueError(_NOT_A_LINK) from None
    if not parts.scheme or not host:
        raise ValueError(_NOT_A_LINK)
    if parts.scheme.lower() != "https" or not _HOST.fullmatch(host) or not _PATH.fullmatch(parts.path):
        raise ValueError(_NOT_HTTPS)
    origin = f"https://{host}" + (f":{port}" if port is not None and port != 443 else "")
    query = parts.query
    if view:
        params = [(k, v) for k, v in parse_qsl(query, keep_blank_values=True) if k != "view"]
        query = urlencode([*params, ("view", view)])
    src = urlunsplit(("https", origin[len("https://"):], parts.path, query, parts.fragment))
    return src, origin, parts.path.rsplit("/", 1)[-1]


def _clamp(height: float) -> int:
    if not isinstance(height, (int, float)) or isinstance(height, bool) or not math.isfinite(height):
        raise ValueError("height must be a number of pixels.")
    return max(_MIN_HEIGHT, min(_MAX_HEIGHT, math.floor(height + 0.5)))


def _attr(value: str) -> str:
    return value.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def embed_snippet(
    embed_url: str,
    view: WebinarView | None = None,
    height: float | None = None,
    title: str | None = None,
) -> str:
    """HTML to paste into a page (a CMS, a site builder): the iframe and a small script that follows the
    height the webinar reports. The script accepts that message only from the webinar's own origin and frame.

    Args:
        embed_url: The webinar's embed link (``Webinar.embed_url``): https, ending ``/embed/webinar/<id>``.
        view: The first screen: ``register``, ``watch`` or ``replay``. Leave it out for the host's choice.
        height: Height before the page reports its own, in pixels (320 to 4000). Default 720.
        title: The iframe's title, for screen readers. Default "Webinar".

    Raises:
        ValueError: ``embed_url`` is not a webinar's https embed link.
    """
    src, origin, embed_id = _src(embed_url, view)
    frame_id = f"autessa-webinar-{embed_id}"
    px = _clamp(720 if height is None else height)
    label = "Webinar" if title is None else title
    return (
        f'<iframe id="{frame_id}" src="{_attr(src)}" title="{_attr(label)}" '
        f'style="width:100%;height:{px}px;border:0" allow="autoplay; fullscreen; picture-in-picture; screen-wake-lock" '
        "allowfullscreen></iframe>\n"
        f"<script>(function(){{var f=document.getElementById('{frame_id}');"
        "window.addEventListener('message',function(e){"
        f"if(e.origin!=='{origin}'||!f||e.source!==f.contentWindow)return;var d=e.data;"
        f"if(d&&d.type==='{_RESIZE}'&&typeof d.height==='number')f.style.height="
        f"Math.max({_MIN_HEIGHT},Math.min({_MAX_HEIGHT},Math.round(d.height)))+'px';}});}})();</script>"
    )
