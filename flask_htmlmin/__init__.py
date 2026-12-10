from functools import wraps
from flask import request, current_app
import warnings
import fastmin

# Options of htmlmin, the minifier before 5.0, that map onto fastmin.
_RENAMED = {
    'remove_comments': lambda v: {'keep_comments': not v},
    'disable_css_min': lambda v: {'minify_css': not v},
}


class HTMLMIN:
    def __init__(self, app=None, **kwargs):
        self.app = app
        if app is not None:
            self.init_app(app)

        opts = {'minify_css': True}
        for name in list(kwargs):
            if name in _RENAMED:
                opts.update(_RENAMED[name](kwargs.pop(name)))
        opts.update(kwargs)
        fastmin.minify_html(b'', **opts)  # fail fast on invalid options
        self.opts = opts

        self._exempt_routes = set()

    def init_app(self, app):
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

    def response_minify(self, response):
        """
        minify response html to decrease traffic
        """

        # a compressed body (gzip, br, ...) is not HTML until decoded
        if (response.content_type == 'text/html; charset=utf-8'
                and not response.content_encoding):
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
            try:
                html = fastmin.minify_html(body, **self.opts)
            except Exception:
                # minifying is best effort, never turn a page into a 500
                current_app.logger.warning(
                    'Flask-HTMLmin: minification failed for %s, '
                    'serving unminified', request.path, exc_info=True)
                return response
            response.set_data(html)
        return response

    def exempt(self, obj):
        """
        decorator to mark a view as exempt from htmlmin.
        """
        name = f'{obj.__module__}.{obj.__name__}'

        @wraps(obj)
        def __inner(*a, **k):
            return obj(*a, **k)

        self._exempt_routes.add(name)
        return __inner
