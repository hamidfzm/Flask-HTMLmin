from json import loads

from flask import Flask, Response, jsonify
from pytest import fixture, raises

from flask_htmlmin import HTMLMIN

app = Flask(__name__)
app.config['TESTING'] = True
app.config['MINIFY_HTML'] = True
htmlmin = HTMLMIN(app=app)

json_resp = dict(
    resp='some unminified json response'
)

html_resp = '''<html>
            <style>
             .h {
               width: 3em
              }
           </style>
            <body>
                <h1 style="width: 3em;;">
                    HTML
                </h1>
            </body>
        </html>'''


@app.route('/')
def html():
    return html_resp


@app.route('/json')
def json():
    return jsonify(json_resp)


@app.route('/exempt')
@htmlmin.exempt
def exempt():
    return html_resp


@fixture
def client():
    client = app.test_client()
    yield client


def test_html_minify(client):
    """ testing HTML minified response """
    resp = client.get('/').data
    assert b'<html> <style>.h{width:3em}</style><body>\
 <h1 style="width:3em"> HTML </h1> </body> </html>' == resp


def test_json_unminified(client):
    """ testing unminified Json response """
    resp = client.get('/json').data
    assert json_resp == loads(resp)


def test_exempt_routes(client):
    """ testing exempt routes """
    resp = client.get('/exempt').data

    assert resp == html_resp.encode()


pages = ['<html><body>' + ''.join(
    f'<div class="c{n}">  item {i}  </div>' for i in range(200)
) + '</body></html>' for n in range(8)]


@app.route('/page/<int:n>')
def page(n):
    return pages[n]


def test_concurrent_requests(client):
    """ shared parser state must not leak between threads (#18) """
    from concurrent.futures import ThreadPoolExecutor

    expected = {n: client.get(f'/page/{n}').data for n in range(8)}

    def fetch(n):
        return app.test_client().get(f'/page/{n % 8}')

    with ThreadPoolExecutor(16) as pool:
        resps = list(pool.map(fetch, range(400)))
    for n, r in enumerate(resps):
        assert r.status_code == 200
        assert r.data == expected[n % 8]


def test_minify_error_serves_original(client, monkeypatch, caplog):
    """ a minifier crash must not turn the page into a 500 (#18) """
    import flask_htmlmin

    class Broken:
        def __init__(self, **kwargs):
            pass

        def minify(self, html):
            raise AssertionError('unexpected call to parse_endtag')

    monkeypatch.setattr(flask_htmlmin, 'Minifier', Broken)
    resp = client.get('/')
    assert resp.status_code == 200
    assert resp.data == html_resp.encode()
    assert 'minification failed' in caplog.text


@app.route('/broken-stream')
def broken_stream():
    def gen():
        yield '<html><body>'
        raise RuntimeError('lost the database')
    return Response(gen(), mimetype='text/html')


def test_streamed_body_error_is_not_swallowed(client):
    """ an error raised by the app's own body must not become a 200 """
    with raises(RuntimeError, match='lost the database'):
        client.get('/broken-stream')


@app.route('/latin1')
def latin1():
    return Response('<p>  caf\xe9  </p>'.encode('latin-1'),
                    content_type='text/html; charset=utf-8')


def test_undecodable_body_served_as_is(client):
    """ a body that is not valid UTF-8 is served unminified, not a 500 """
    resp = client.get('/latin1')
    assert resp.status_code == 200
    assert resp.data == '<p>  caf\xe9  </p>'.encode('latin-1')
