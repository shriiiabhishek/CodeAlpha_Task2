from http import cookies
from django.conf import settings

# Enable CHIPS Partitioned cookie attribute on Python 3.11 / Django 3.2 SimpleCookie.
cookies.Morsel._reserved['partitioned'] = 'Partitioned'
cookies.Morsel._flags.add('partitioned')


def _is_https_request(request):
    if request.is_secure():
        return True
    if request.META.get('HTTP_X_FORWARDED_PROTO', '').lower() == 'https':
        return True
    if request.META.get('HTTP_ORIGIN', '').startswith('https://'):
        return True
    if request.META.get('HTTP_REFERER', '').startswith('https://'):
        return True
    host = request.META.get('HTTP_X_FORWARDED_HOST') or request.META.get('HTTP_HOST') or ''
    if '.run.app' in host:
        return True
    return False


class IframeCompatibleCookiesMiddleware:
    """
    Normalizes proxy HTTPS detection behind Cloud Run + Nginx and emits
    SameSite=None; Secure; Partitioned cookies in HTTPS iframe environments while
    keeping SameSite=Lax for plain HTTP localhost testing.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        is_https = _is_https_request(request)
        if is_https:
            request.META['HTTP_X_FORWARDED_PROTO'] = 'https'

        response = self.get_response(request)

        for cookie_name in (settings.SESSION_COOKIE_NAME, settings.CSRF_COOKIE_NAME):
            if cookie_name in response.cookies:
                cookie = response.cookies[cookie_name]
                if is_https:
                    cookie['samesite'] = 'None'
                    cookie['secure'] = True
                    cookie['partitioned'] = True
                else:
                    cookie['samesite'] = 'Lax'
                    cookie['secure'] = False
                    if 'partitioned' in cookie:
                        del cookie['partitioned']

        return response
