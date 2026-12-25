from collections.abc import Callable
from typing import Any, TypeVar
import re
import warnings

from flask import Flask, Response, request, current_app
import fastmin

F = TypeVar('F', bound=Callable[..., Any])

# Options of htmlmin, the minifier before 5.0, that map onto fastmin.
_RENAMED: dict[str, Callable[[bool], dict[str, bool]]] = {
    'remove_comments': lambda v: {'keep_comments': not v},
    'disable_css_min': lambda v: {'minify_css': not v},
}

_META_CHARSET = re.compile(
    rb'<meta[^<>]*charset\s*=\s*(?:["\']\s*)?([^\s"\'/<>;]+)', re.I)


def _is_utf8(body: bytes) -> bool:
    """
    whether a page sent without a charset can be labelled UTF-8.
    """
    if b'\x1b' in body:
        return False  # ISO-2022-JP: escape codes that pass for ASCII
    # a charset in the header would override the one the page names
    if any(name.lower() not in (b'utf-8', b'utf8')
           for name in _META_CHARSET.findall(body)):
        return False
    try:
        body.decode()
    except UnicodeDecodeError:
        return False
    return True


class HTMLMIN:
    def __init__(self, app: Flask | None = None, **kwargs: bool) -> None:
        # validate before registering on the app, so a bad option leaves
        # no half-built hook behind
        opts: dict[str, bool] = {'minify_css': True}
        for name in list(kwargs):
            if name in _RENAMED:
                opts.update(_RENAMED[name](kwargs.pop(name)))
        opts.update(kwargs)
        fastmin.minify_html(b'', **opts)  # fail fast on invalid options
        self.opts = opts
        self._exempt_routes: set[str] = set()

        self.app = app
        if app is not None:
            self.init_app(app)

    def init_app(self, app: Flask) -> None:
        app.config.setdefault('MINIFY_HTML', False)

        if 'MINIFY_PAGE' in app.config:
            app.config['MINIFY_HTML'] = app.config['MINIFY_PAGE']
            warnings.warn(
                'MINIFY_PAGE is deprecated, use MINIFY_HTML instead',
                DeprecationWarning,
                stacklevel=2
            )

        if app.config['MINIFY_HTML']:
            app.after_request(self.response_minify)

    def response_minify(self, response: Response) -> Response:
        """
        minify response html to decrease traffic
        """

        # fastmin writes entities as UTF-8, which garbles any other charset
        charset = response.mimetype_params.get('charset', '')
        # a compressed body (gzip, br, ...) is not HTML until decoded, and
        # a 206 body is a byte range that Content-Range must still describe
        if ((response.mimetype or '').lower() == 'text/html'
                and charset.lower() in ('', 'utf-8', 'utf8')
                and not response.content_encoding
                and response.status_code != 206):
            endpoint = request.endpoint or ''
            view_func = current_app.view_functions.get(endpoint, None)
            name = (
                f'{view_func.__module__}.{view_func.__name__}'
                if view_func else ''
            )
            if name in self._exempt_routes:
                return response

            response.direct_passthrough = False
            # read outside the try: errors from the app's own (streamed)
            # body must still surface as errors, not as an empty 200
            body = response.get_data()
            if not charset and not _is_utf8(body):
                return response
            try:
                html = fastmin.minify_html(body, **self.opts)
            except Exception:
                # minifying is best effort, never turn a page into a 500
                current_app.logger.warning(
                    'Flask-HTMLmin: minification failed for %s, '
                    'serving unminified', request.path, exc_info=True)
                return response
            response.set_data(html)
            if not charset:
                # undeclared, browsers would guess windows-1252
                response.mimetype_params['charset'] = 'utf-8'
        return response

    def exempt(self, obj: F) -> F:
        """
        decorator to mark a view as exempt from htmlmin.
        """
        # return the view itself: a wrapper would hide that it is async
        self._exempt_routes.add(f'{obj.__module__}.{obj.__name__}')
        return obj
