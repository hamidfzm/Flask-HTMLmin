
Flask-HTMLmin
=============
[![PyPI version](https://badge.fury.io/py/Flask-HTMLmin.svg)](https://badge.fury.io/py/Flask-HTMLmin)
![Supported Python Versions](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14%20%7C%203.15-blue.svg)
[![License](https://img.shields.io/badge/License-BSD%203--Clause-orange.svg)](LICENSE)
[![tests](https://github.com/hamidfzm/Flask-HTMLmin/actions/workflows/tests.yml/badge.svg)](https://github.com/hamidfzm/Flask-HTMLmin/actions/workflows/tests.yml)
[![codecov](https://codecov.io/gh/hamidfzm/Flask-HTMLmin/branch/main/graph/badge.svg)](https://codecov.io/gh/hamidfzm/Flask-HTMLmin)

Minify flask `text/html` mime type responses.
Just add `MINIFY_HTML = True` to your deployment config to minify HTML and text responses of your flask application.
Minifying is done by [fastmin](https://github.com/hamidfzm/fastmin), a Rust minifier whose output is checked against Chromium: the minified page parses to the same document as the original.
If minification fails for a response, the original response is served and a warning is logged.
Streamed HTML responses are read in full before minifying; mark routes that must stream with `@htmlmin.exempt`.

Requires Python 3.11+ and Flask 3.1.3+. Safe under threaded, multi-process and async (`async def` view) deployments.


Installation
------------
To install Flask-HTMLmin, simply use pip:

    pip install Flask-HTMLmin

Or use pipenv:

    pipenv install Flask-HTMLmin

Or use poetry:

    poetry add Flask-HTMLmin

Or alternatively, you can download the repository and install it manually by doing:

    git clone git@github.com:hamidfzm/Flask-HTMLmin.git
    cd Flask-HTMLmin
    pip install .


Example
-------
```python
from flask import Flask, render_template
from flask_htmlmin import HTMLMIN
    
app = Flask(__name__)
app.config['MINIFY_HTML'] = True

htmlmin = HTMLMIN(app)
# or you can use HTMLMIN().init_app(app)
# pass fastmin options as keyword flags; CSS is minified by default
# example:
# htmlmin = HTMLMIN(app, keep_comments=True, minify_js=True)


@app.route('/')
def main():
    # index.html will be minimized !!!
    return render_template('index.html')


@app.route('/exempt')
@htmlmin.exempt
def exempted_route():
    # index.html will be exempted and not blessed by holy htmlmin !!!
    return render_template('index.html')


if __name__ == '__main__':
    app.run()
```

Options
-------
Keyword arguments to `HTMLMIN` are passed to `fastmin.minify_html`. All are off by default except `minify_css`:

| Option | Effect |
|---|---|
| `minify_css` | Minify `<style>` and `style` attributes (on by default). |
| `minify_js` | Minify `<script>` contents. |
| `keep_comments` | Keep HTML comments. |
| `keep_closing_tags` | Keep end tags that HTML allows to omit. |
| `keep_html_and_head_opening_tags` | Keep `<html>` and `<head>`. |
| `preserve_brace_template_syntax` | Leave `{{ }}`, `{% %}` and `{# #}` alone. |

See fastmin's README for the full list. Upgrading from 4.x: `remove_comments=False` and `disable_css_min=True` still work. Other htmlmin options raise `TypeError`.


Development
-----------

    pip install -e . --group dev
    pytest
    flake8 flask_htmlmin test.py


TODO
----
- [x] Test cases
- [x] Route (or URL rule) exemption
- [x] Minify inline CSS
- [x] Minify inline Javascript (`minify_js=True`)
- [ ] Type hints
