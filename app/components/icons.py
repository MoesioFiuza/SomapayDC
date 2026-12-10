from __future__ import annotations

from dash import html


def _i(nome: str, grande: bool = False) -> html.Span:
    classes = f"ji-i ji-i-{nome}" + (" ji-i-lg" if grande else "")
    return html.Span(className=classes, **{"aria-hidden": "true"})


def mark() -> html.Span:
    return _i("mark", grande=True)


def layout() -> html.Span:
    return _i("layout")


def building() -> html.Span:
    return _i("building")


def map_pin() -> html.Span:
    return _i("map")


def clock() -> html.Span:
    return _i("clock")


def file_stack() -> html.Span:
    return _i("file")


def cross() -> html.Span:
    return _i("cross")


def shield() -> html.Span:
    return _i("shield")


def panel() -> html.Span:
    return _i("panel")


def sun() -> html.Span:
    return _i("sun")


def moon() -> html.Span:
    return _i("moon")


def info() -> html.Span:
    return _i("info")
