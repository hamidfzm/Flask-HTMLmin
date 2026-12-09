
Flask-HTMLmin
=============
[![PyPI version](https://badge.fury.io/py/Flask-HTMLmin.svg)](https://badge.fury.io/py/Flask-HTMLmin)
![Supported Python Versions](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14%20%7C%203.15-blue.svg)
[![License](https://img.shields.io/badge/License-BSD%203--Clause-orange.svg)](LICENSE)
[![tests](https://github.com/hamidfzm/Flask-HTMLmin/actions/workflows/tests.yml/badge.svg)](https://github.com/hamidfzm/Flask-HTMLmin/actions/workflows/tests.yml)
[![codecov](https://codecov.io/gh/hamidfzm/Flask-HTMLmin/branch/main/graph/badge.svg)](https://codecov.io/gh/hamidfzm/Flask-HTMLmin)

Minify flask `text/html` mime type responses.
Just add `MINIFY_HTML = True` to your deployment config to minify HTML and text responses of your flask application.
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
# pass additional parameters to htmlmin
# HTMLMIN(app, **kwargs)
# example:
# htmlmin = HTMLMIN(app, remove_comments=False, remove_empty_space=True, disable_css_min=True)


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
- [ ] Minify inline Javascript
- [ ] Type hints
