"""Entrypoint da interface Juris Intelligence."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["FLASK_SKIP_DOTENV"] = "1"

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from dash import ALL, ClientsideFunction, Dash, Input, Output, State, ctx
from dash.exceptions import PreventUpdate

from app.components.app_shell import app_shell
from app.components.filter_bar import filter_bar
from app.identity import PRODUTO
from app.layouts.geografia import layout_geografia, registrar as registrar_geo
from app.layouts.instituicoes import layout_instituicoes, registrar as registrar_inst
from app.layouts.overview import layout_visao_geral, opcoes_assunto, registrar as registrar_visao
from app.layouts.temporal import layout_temporal, registrar as registrar_tmp
from app.layouts.processos import layout_processos, registrar as registrar_proc
from app.layouts.cruzamentos import layout_cruzamentos, registrar as registrar_cruz
from app.layouts.qualidade import layout_qualidade, registrar as registrar_qual

_INDEX = """<!DOCTYPE html>
<html>
    <head>
        {%metas%}
        <title>{%title%}</title>
        <script>
        (function(){
          try {
            var q = new URLSearchParams(location.search).get("theme");
            var t = (q === "dark" || q === "light") ? q : (localStorage.getItem("ji-theme") || "light");
            if (q === "dark" || q === "light") localStorage.setItem("ji-theme", t);
            document.documentElement.setAttribute("data-theme", t);
            document.documentElement.style.colorScheme = t;
          } catch (e) {
            document.documentElement.setAttribute("data-theme", "light");
          }
        })();
        </script>
        {%favicon%}
        {%css%}
    </head>
    <body>
        {%app_entry%}
        <footer>
            {%config%}
            {%scripts%}
            {%renderer%}
        </footer>
    </body>
</html>
"""

_PAGINAS = {
    "visao-geral": "Visão geral",
    "instituicoes": "Instituições",
    "geografia": "Geografia",
    "temporal": "Temporal",
    "processos": "Processos",
    "cruzamentos": "Cruzamentos",
    "qualidade": "Qualidade dos dados",
}


def criar_app() -> Dash:
    pasta = Path(__file__).resolve().parent
    app = Dash(
        __name__,
        assets_folder=str(pasta / "assets"),
        title=PRODUTO,
        update_title="Atualizando…",
        suppress_callback_exceptions=True,
    )
    app.index_string = _INDEX
    app.layout = app_shell(
        visao=layout_visao_geral(),
        instituicoes=layout_instituicoes(),
        geografia=layout_geografia(),
        temporal=layout_temporal(),
        processos=layout_processos(),
        cruzamentos=layout_cruzamentos(),
        qualidade=layout_qualidade(),
        filtros=filter_bar(opcoes_assunto()),
    )
    registrar_visao(app)
    registrar_inst(app)
    registrar_geo(app)
    registrar_tmp(app)
    registrar_proc(app)
    registrar_cruz(app)
    registrar_qual(app)

    @app.callback(
        Output("store-pagina", "data"),
        Input({"tipo": "nav", "pagina": ALL}, "n_clicks"),
        prevent_initial_call=True,
    )
    def _navegar(_clicks):
        trig = ctx.triggered_id
        if not isinstance(trig, dict):
            raise PreventUpdate
        pagina = trig.get("pagina")
        if pagina not in _PAGINAS:
            raise PreventUpdate
        return pagina

    @app.callback(
        Output("pag-visao-geral", "style"),
        Output("pag-instituicoes", "style"),
        Output("pag-geografia", "style"),
        Output("pag-temporal", "style"),
        Output("pag-processos", "style"),
        Output("pag-cruzamentos", "style"),
        Output("pag-qualidade", "style"),
        Output("topo-pagina", "children"),
        Output({"tipo": "nav", "pagina": ALL}, "className"),
        Input("store-pagina", "data"),
        State({"tipo": "nav", "pagina": ALL}, "id"),
    )
    def _mostrar(pagina, ids):
        pagina = pagina or "visao-geral"
        vis = {"display": "block"}
        hid = {"display": "none"}
        estilos = {
            "visao-geral": vis if pagina == "visao-geral" else hid,
            "instituicoes": vis if pagina == "instituicoes" else hid,
            "geografia": vis if pagina == "geografia" else hid,
            "temporal": vis if pagina == "temporal" else hid,
            "processos": vis if pagina == "processos" else hid,
            "cruzamentos": vis if pagina == "cruzamentos" else hid,
            "qualidade": vis if pagina == "qualidade" else hid,
        }
        classes = []
        for item in ids or []:
            chave = item.get("pagina")
            if chave in _PAGINAS:
                classes.append("ji-nav-item is-active" if chave == pagina else "ji-nav-item")
            else:
                classes.append("ji-nav-item is-soon")
        return (
            estilos["visao-geral"],
            estilos["instituicoes"],
            estilos["geografia"],
            estilos["temporal"],
            estilos["processos"],
            estilos["cruzamentos"],
            estilos["qualidade"],
            _PAGINAS[pagina],
            classes,
        )

    @app.callback(
        Output("store-pagina", "data", allow_duplicate=True),
        Input("btn-ir-geo", "n_clicks"),
        Input("btn-ir-inst", "n_clicks"),
        Input("btn-ir-inst-qual", "n_clicks"),
        Input({"tipo": "ir-proc", "src": ALL}, "n_clicks"),
        prevent_initial_call=True,
    )
    def _atalhos(_g, _i, _iq, _p):
        trig = ctx.triggered_id
        if trig in {"btn-ir-inst", "btn-ir-inst-qual"}:
            return "instituicoes"
        if trig == "btn-ir-geo":
            return "geografia"
        if isinstance(trig, dict) and trig.get("tipo") == "ir-proc":
            return "processos"
        raise PreventUpdate

    app.clientside_callback(
        ClientsideFunction(namespace="juris", function_name="toggleSidebar"),
        Output("sidebar-collapsed", "data"),
        Output("ji-shell", "className"),
        Input("btn-sidebar", "n_clicks"),
        State("sidebar-collapsed", "data"),
    )
    app.clientside_callback(
        ClientsideFunction(namespace="juris", function_name="toggleTheme"),
        Output("store-tema", "data"),
        Input("btn-tema", "n_clicks"),
        State("store-tema", "data"),
    )
    return app


if __name__ == "__main__":
    criar_app().run(
        debug=os.environ.get("DASH_DEBUG") == "1",
        host="127.0.0.1",
        port=8050,
    )
