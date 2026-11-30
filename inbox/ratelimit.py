import time
from functools import wraps
from django.conf import settings
from django.core.cache import cache
from django.http import HttpResponse


def get_client_ip(request) -> str:
    if getattr(settings, "TRUST_PROXY_HEADERS", False):
        ip = request.META.get("HTTP_X_REAL_IP")
        if ip:
            return ip.strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def rate_limit(scope: str, setting_prefix: str):
    """Фиксированное окно: не более LIMIT запросов за WINDOW секунд с одного IP"""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            limit = getattr(settings, f"{setting_prefix}_LIMIT")
            window = getattr(settings, f"{setting_prefix}_WINDOW")

            now = int(time.time())
            bucket = now // window
            key = f"rl:{scope}:{get_client_ip(request)}:{bucket}"

            cache.add(key, 0, timeout=window + 1)
            try:
                count = cache.incr(key)
            except ValueError:      # Ключ истек между add и incr
                cache.add(key, 1, timeout=window + 1)
                count += 1

            if count > limit:
                retry_after = window - (now % window)
                response = HttpResponse(
                    f"Слишком много запросов. Повторите через {retry_after} c.",
                    status=429,
                    content_type='text/plain; charset=utf-8',
                )
                response["Retry-After"] = str(retry_after)
                return response

            return view(request, *args, **kwargs)

        return wrapper

    return decorator

