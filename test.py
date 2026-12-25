import gzip
from io import BytesIO
from json import loads
from time import perf_counter

from flask import Flask, Response, jsonify, request, send_file
from pytest import fixture, mark, raises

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


gzip_body = gzip.compress(html_resp.encode())


@app.route('/gzip')
def gzipped():
    return Response(gzip_body, content_type='text/html; charset=utf-8',
                    headers={'Content-Encoding': 'gzip'})


row_partial = '<p id="msg">Saved</p>\n<tr id="row1"><td>x</td></tr>'
noscript_page = ('<noscript><img src="/p" alt="&lt;/noscript&gt;'
                 '&lt;img src=x onerror=alert(1)&gt;"></noscript><p>y</p>')


@app.route('/row')
def row():
    return row_partial


@app.route('/noscript')
def noscript():
    return noscript_page


@fixture
def client():
    client = app.test_client()
    yield client


def test_html_minify(client):
    """ testing HTML minified response """
    resp = client.get('/').data
    assert resp == (b'<style>.h{width:3em}</style>'
                    b'<body><h1 style=width:3em>HTML</h1>')


def test_json_unminified(client):
    """ testing unminified Json response """
    resp = client.get('/json').data
    assert json_resp == loads(resp)


def test_exempt_routes(client):
    """ testing exempt routes """
    resp = client.get('/exempt').data

    assert resp == html_resp.encode()


@app.route('/exempt-async')
@htmlmin.exempt
async def exempt_async():
    return html_resp


def test_exempt_async_route(client):
    """ an exempt async view must still be run as async """
    resp = client.get('/exempt-async')
    assert resp.status_code == 200
    assert resp.data == html_resp.encode()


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

    def broken(html, **opts):
        raise OSError('native library failed')

    monkeypatch.setattr(flask_htmlmin.fastmin, 'minify_html', broken)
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


def test_undecodable_body_keeps_its_bytes(client):
    """ a body that is not valid UTF-8 is minified as bytes, not a 500 """
    resp = client.get('/latin1')
    assert resp.status_code == 200
    assert resp.data == '<p>caf\xe9'.encode('latin-1')


def test_old_options_still_work():
    """ htmlmin's remove_comments and disable_css_min map onto fastmin """
    h = HTMLMIN(remove_comments=False, disable_css_min=True)
    assert h.opts == {'minify_css': False, 'keep_comments': True}
    js = HTMLMIN(minify_js=True)
    assert js.opts == {'minify_css': True, 'minify_js': True}


def test_unknown_option_fails_fast():
    with raises(TypeError):
        HTMLMIN(remove_empty_space=True)


def test_bad_option_registers_nothing():
    """ a caught option error must not leave a hook that 500s every page """
    other = Flask(__name__)
    other.config['MINIFY_HTML'] = True
    other.route('/')(lambda: html_resp)
    with raises(TypeError):
        HTMLMIN(other, remove_empty_space=True)
    resp = other.test_client().get('/')
    assert resp.status_code == 200
    assert resp.data == html_resp.encode()


@app.route('/file')
def html_file():
    return send_file(BytesIO(html_resp.encode()), mimetype='text/html',
                     download_name='page.html')


def test_range_request_gets_the_requested_bytes(client):
    """ a 206 body must be the slice Content-Range describes """
    full = html_resp.encode()
    resp = client.get('/file', headers={'Range': 'bytes=0-99'})
    assert resp.status_code == 206
    assert resp.headers['Content-Range'] == f'bytes 0-99/{len(full)}'
    assert resp.data == full[:100]
    assert client.get('/file').data == client.get('/').data


@app.route('/style-in-script')
def style_in_script():
    return ('<script>var s = "<style>a { color: red }</style>";</script>'
            '<p style="content: \'a;  b\'">x</p>')


def test_css_in_strings_untouched(client):
    """ the regex CSS pass before 5.0 rewrote text in strings """
    resp = client.get('/style-in-script').data
    assert b'"<style>a { color: red }</style>"' in resp
    assert b"a;  b" in resp


def test_compressed_body_untouched(client):
    """ a gzip body is not HTML until decoded, so it passes through """
    resp = client.get('/gzip')
    assert resp.data == gzip_body
    assert gzip.decompress(resp.data).decode() == html_resp


def test_htmx_row_partial_keeps_its_row(client):
    """ a fragment swapped into a table keeps its <tr> """
    data = client.get('/row').data
    assert b'<tr' in data and b'row1' in data


def test_escaped_noscript_end_stays_escaped(client):
    """ escaped </noscript> in an attribute must not become markup """
    assert client.get('/noscript').data == noscript_page.encode()


@app.route('/typed', methods=['POST'])
def typed():
    """ serve the posted bytes under the posted Content-Type """
    return Response(request.get_data(), content_type=request.content_type)


@mark.parametrize('content_type', [
    'text/html; charset=utf-8',
    'text/html;charset=utf-8',
    'text/html; charset=UTF-8',
    'text/html; charset="utf-8"',
    'text/html; charset=utf8',
    'Text/HTML; charset=utf-8',
    'text/html; charset=utf-8; profile=x',
])
def test_any_spelling_of_utf8_html_is_minified(client, content_type):
    """ the header is matched by meaning, not as an exact string (#45) """
    resp = client.post('/typed', data=html_resp, content_type=content_type)
    assert resp.data == client.get('/').data
    assert resp.content_type == content_type


def test_html_without_charset_is_minified_as_utf8(client):
    """ fastmin writes entities as UTF-8, which browsers must be told """
    resp = client.post('/typed', data='<p>  &copy; caf\xe9  </p>',
                       content_type='text/html')
    assert resp.data == '<p>\xa9 caf\xe9'.encode()
    assert resp.content_type == 'text/html; charset=utf-8'


@mark.parametrize('content_type, encoding', [
    ('text/html; charset=iso-8859-1', 'latin-1'),
    ('text/html; charset=utf-16', 'utf-16'),
    ('text/plain; charset=utf-8', 'utf-8'),
    ('application/xhtml+xml; charset=utf-8', 'utf-8'),
])
def test_other_types_and_charsets_untouched(client, content_type, encoding):
    """ UTF-8 written into a page in another charset would garble it """
    body = '<p>  &copy; caf\xe9  </p>'.encode(encoding)
    resp = client.post('/typed', data=body, content_type=content_type)
    assert resp.data == body
    assert resp.content_type == content_type


@mark.parametrize('body', [
    '<p>  &copy; caf\xe9  </p>'.encode('latin-1'),
    '<meta charset="iso-2022-jp"><p>  \u65e5\u672c  '.encode('iso-2022-jp'),
    b'<title>' + b'x' * 2000 + b'</title><meta http-equiv="Content-Type" '
    b'content="text/html; charset=Shift_JIS"><p>  &copy;  </p>',
    '<p>  \u65e5\u672c  '.encode('iso-2022-jp'),
], ids=['not-utf8', 'meta-charset', 'late-meta-http-equiv', 'escape-coded'])
def test_undeclared_page_in_another_charset_untouched(client, caplog, body):
    """ labelling it UTF-8 would override the charset the page names """
    resp = client.post('/typed', data=body, content_type='text/html')
    assert resp.data == body
    assert resp.content_type == 'text/html'
    assert not caplog.records


def test_undeclared_page_with_utf8_meta_is_minified(client):
    body = '<meta charset="UTF-8"><p>  caf\xe9  </p>'
    resp = client.post('/typed', data=body, content_type='text/html')
    assert len(resp.data) < len(body.encode())
    assert resp.content_type == 'text/html; charset=utf-8'


def test_charset_search_is_linear(client):
    """ a run of spaces after charset= once took seconds for 31 KB """
    body = b'<meta charset=' + b' ' * 32000 + b'<p>'
    start = perf_counter()
    client.post('/typed', data=body, content_type='text/html')
    assert perf_counter() - start < 1
