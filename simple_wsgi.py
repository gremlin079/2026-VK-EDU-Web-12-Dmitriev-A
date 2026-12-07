from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import parse_qs


BASE_DIR = Path(__file__).resolve().parent
SAMPLE_FILE = BASE_DIR / "static" / "sample.html"

TIMESTAMP_MARKER = b"2000-01-01 00:00:00"


def application(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET").upper()
    path = environ.get("PATH_INFO", "/")

    if method == "GET" and path == "/sample.html":
        try:
            body = SAMPLE_FILE.read_bytes()
        except OSError:
            start_response(
                "404 Not Found",
                [("Content-Type", "text/plain; charset=utf-8")]
            )
            return [b"Sample file not found"]

        start_response(
            "200 OK",
            [
                ("Content-Type", "text/html; charset=utf-8"),
                ("Content-Length", str(len(body)))
            ]
        )
        return [body]

    if method == "GET" and path == "/dynamic":
        try:
            body = SAMPLE_FILE.read_bytes()
        except OSError:
            start_response(
                "500 Internal Server Error",
                [("Content-Type", "text/plain; charset=utf-8")]
            )
            return [b"Cannot read sample file"]

        current_time = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ).encode("ascii")

        body = body.replace(
            TIMESTAMP_MARKER,
            current_time,
            1
        )

        start_response(
            "200 OK",
            [
                ("Content-Type", "text/html; charset=utf-8"),
                ("Content-Length", str(len(body)))
            ]
        )
        return [body]

    if method not in ("GET", "POST"):
        start_response(
            "405 Method Not Allowed",
            [("Content-Type", "text/plain; charset=utf-8")]
        )
        return [b"Method Not Allowed"]

    get_params = parse_qs(
        environ.get("QUERY_STRING", ""),
        keep_blank_values=True
    )

    post_params = {}

    if method == "POST":
        try:
            content_length = int(
                environ.get("CONTENT_LENGTH") or 0
            )
        except ValueError:
            content_length = 0

        body = environ["wsgi.input"].read(
            content_length
        ).decode("utf-8", errors="replace")

        content_type = environ.get(
            "CONTENT_TYPE", ""
        ).split(";")[0].strip().lower()

        if content_type == "application/x-www-form-urlencoded":
            post_params = parse_qs(
                body,
                keep_blank_values=True
            )
        elif body:
            post_params = {"raw_body": [body]}

    def render_params(params):
        if not params:
            return "<p>Параметры отсутствуют</p>"

        result = "<ul>"

        for key, values in params.items():
            for value in values:
                result += (
                    f"<li><b>{escape(str(key))}</b>: "
                    f"{escape(str(value))}</li>"
                )

        return result + "</ul>"

    page = f"""
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <title>Simple WSGI</title>
    </head>
    <body>
        <h1>Simple WSGI application</h1>

        <p>Метод запроса: {method}</p>

        <h2>GET-параметры</h2>
        {render_params(get_params)}

        <h2>POST-параметры</h2>
        {render_params(post_params)}

        <h2>Проверка GET</h2>
        <form method="get">
            <input name="name" placeholder="Имя">
            <input name="age" placeholder="Возраст">
            <button type="submit">Отправить GET</button>
        </form>

        <h2>Проверка POST</h2>
        <form method="post">
            <input name="name" placeholder="Имя">
            <input name="message" placeholder="Сообщение">
            <button type="submit">Отправить POST</button>
        </form>
    </body>
    </html>
    """

    response = page.encode("utf-8")

    start_response(
        "200 OK",
        [
            ("Content-Type", "text/html; charset=utf-8"),
            ("Content-Length", str(len(response)))
        ]
    )

    return [response]
