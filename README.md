
Flask-HTMLmin
=============
[![PyPI version](https://badge.fury.io/py/Flask-HTMLmin.svg)](https://badge.fury.io/py/Flask-HTMLmin)
![Supported Python Versions](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14%20%7C%203.15-blue.svg)
[![License](https://img.shields.io/badge/License-BSD%203--Clause-orange.svg)](LICENSE)
[![tests](https://github.com/hamidfzm/Flask-HTMLmin/actions/workflows/tests.yml/badge.svg)](https://github.com/hamidfzm/Flask-HTMLmin/actions/workflows/tests.yml)
[![codecov](https://codecov.io/gh/hamidfzm/Flask-HTMLmin/branch/main/graph/badge.svg)](https://codecov.io/gh/hamidfzm/Flask-HTMLmin)

Minify flask `text/html` mime type responses.
Just add `MINIFY_HTML = True` to your deployment config to minify HTML and text responses of your flask application.
Minifying is done by [fastmin](https://github.com/hamidfzm/fastmin), a Rust minifier tested in Chromium: on its test cases and a corpus of real pages, the minified page gives the same DOM, rendered text, computed styles and script syntax trees as the original. It does not read your stylesheets, so CSS that changes an element's default `display` or `white-space` can make removed whitespace visible; fastmin's [`docs/differences.md`](https://github.com/hamidfzm/fastmin/blob/main/docs/differences.md) lists this and its other limits.
If minification fails for a response, the original response is served and a warning is logged. Only UTF-8 pages are minified; a `text/html` response sent without a charset gets `charset=utf-8` added to its `Content-Type`, unless its body is not UTF-8 or a `<meta>` tag names another charset, in which case it is left alone. Responses that are already compressed (a `Content-Encoding` header is set) and partial responses (`206`, from `Range` requests) are left alone.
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

The output is smaller than htmlmin's and looks different. Attribute quotes are dropped where HTML allows it, end tags HTML allows to omit (`</p>`, `</li>`, `</body>`) and the `<html>` and `<head>` tags are left out, comments are removed, and whitespace is removed at the edges of blocks and next to them. Whitespace between inline elements stays. Use `keep_closing_tags`, `keep_html_and_head_opening_tags` and `keep_comments` if something downstream needs end tags, `<html>`/`<head>` or comments; dropped quotes and removed whitespace cannot be turned off.

Three htmlmin features are gone. htmlmin kept comments that start with `<!--!` and conditional comments such as `<!--[if mso]>`; fastmin removes them unless `keep_comments=True`, which keeps every comment. htmlmin also kept the whitespace of any element with a `pre` attribute and removed the attribute; fastmin treats `pre` as an ordinary attribute, so use a `<pre>` element or `@htmlmin.exempt` for preformatted text.


Compared with 4.x
-----------------
Flask-HTMLmin 4.0.0 (htmlmin2 and cssmin) against 5.0.0 (fastmin 0.1.0), both with default options, on 1,113 public documentation pages (system docs, CUDA and Nsight docs, HTML files shipped in npm packages and a sample of Rust's docs; 22 KB median, 47 MB in all). Measured through Flask's test client with an app that returns each page, on Python 3.14 and an i9-13900KF limited to 8 logical CPUs.

| | 4.0.0 | 5.0.0 |
|---|---|---|
| Size saved | 5.2% | 12.2% |
| Minify time per response, median | 1.9 ms | 0.4 ms |
| Minify time per response, 95th percentile | 12 to 13 ms | 1.8 to 1.9 ms |
| Requests per second, 1 thread | about 180 | about 1,040 |
| Requests per second, 8 threads | about 175 | 3,100 to 3,400 |

htmlmin is pure Python and holds the GIL, so 4.x gets nothing from more threads; fastmin releases the GIL while it minifies, so the rest of the app can run meanwhile. 28 of the pages (2.5%) were served unminified by 5.0.0 because their markup needs repairs browsers make that fastmin does not model (see [`docs/differences.md`](https://github.com/hamidfzm/fastmin/blob/main/docs/differences.md)); 4.0.0 minified them. Those pages count toward the size saved above.


Development
-----------

    pip install -e . --group dev
    pytest
    flake8 flask_htmlmin test.py
    mypy --strict flask_htmlmin


See [CONTRIBUTING.md](CONTRIBUTING.md) for the conventions and how to send a change.

TODO
----
- [x] Test cases
- [x] Route (or URL rule) exemption
- [x] Minify inline CSS
- [x] Minify inline Javascript (`minify_js=True`)
- [x] Type hints
