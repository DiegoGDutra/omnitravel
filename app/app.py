"""Aplicação local de campanhas de cortes: coleta, filtra e mostra tudo no navegador.

Uso: python app/app.py   (abre http://127.0.0.1:8765 sozinho)
Junta o coletor, o filtro de política/apostas, a marcação de novas, o histórico
a lista de fontes manuais e o detector de momentos
das lives (momentos.py) numa página só. Escuta apenas em 127.0.0.1.
Requer Python 3.10+ e nenhuma dependência externa.
"""
import json
import re
import sys
import threading
import urllib.parse
import webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PASTA = Path(__file__).resolve().parent
RAIZ = PASTA.parent
SKILL = RAIZ / "skills" / "campanhas-de-cortes"
sys.path.insert(0, str(SKILL))
import coletar  # noqa: E402
import cortes  # noqa: E402
import momentos  # noqa: E402

DADOS = RAIZ / "dados"  # histórico: uma coleta por arquivo JSON
PORTA = 8765
# Regra 2 aplicada ao texto (título, criador, descrição), não só à categoria.
FORA_TEXTO = re.compile(r"pol[ií]tic|elei[çc][aã]o|candidat|partido|governo|apostas?\b|cassino|casino|"
                        r"gambl|\bslots?\b|tigrinho|\bbets?\b|\bbet365|roleta|roulette|poker", re.I)


def cpm(pagamento):
    """Valor por mil views como número, para ordenar; None se o pagamento não for por mil views."""
    m = re.search(r"([\d.,]+)\s*por mil views", pagamento or "")
    if not m:
        return None
    s = m.group(1).rstrip(".,")
    s = s.replace(",", "") if "." in s else s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def chave(c):
    # Ssemble usa o mesmo link para todas as campanhas: o título entra na chave.
    return f"{c.get('fonte')}|{c.get('titulo')}|{c.get('link')}"


def preparar(coleta, anterior):
    """Tira política/apostas pelo texto, marca novas, calcula CPM e ordena (maior CPM primeiro)."""
    vistas = {chave(c) for c in anterior["campanhas"]} if anterior else None
    ficam, fora = [], 0
    for c in coleta["campanhas"]:
        texto = " ".join(str(c.get(k) or "") for k in ("titulo", "criador", "descricao", "categoria"))
        if FORA_TEXTO.search(texto):
            fora += 1
            continue
        c["cpm"] = cpm(c.get("pagamento"))
        c["nova"] = vistas is not None and chave(c) not in vistas
        ficam.append(c)
    # ponytail: ordena US$ e R$ juntos sem converter; nenhuma fonte do coletor paga em R$ por mil hoje
    ficam.sort(key=lambda c: (c["cpm"] is None, -(c["cpm"] or 0)))
    return {**coleta, "campanhas": ficam, "excluidas": fora}


def fontes_manuais(md=None):
    """Linhas 'manual' da tabela de fontes.md: [{nome, link, obs}]."""
    md = md if md is not None else (SKILL / "fontes.md").read_text(encoding="utf-8")
    out = []
    for linha in md.splitlines():
        partes = [p.strip() for p in linha.strip().strip("|").split("|")]
        if len(partes) == 4 and partes[2] == "manual":
            out.append({"nome": partes[0], "link": partes[1] or None, "obs": partes[3]})
    return out


def ultima():
    arquivos = sorted(DADOS.glob("*.json"))
    return json.loads(arquivos[-1].read_text(encoding="utf-8")) if arquivos else None


def nova_coleta():
    resultado = preparar(coletar.coletar(), ultima())
    DADOS.mkdir(exist_ok=True)
    nome = datetime.now().strftime("%Y-%m-%dT%H%M%S") + ".json"
    (DADOS / nome).write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    return resultado


ARQ_MOMENTOS = DADOS / "momentos.jsonl"
VIGIAS = {}  # canal -> momentos.Vigia
TRAVA = threading.Lock()


def estado_cortes():
    return {"chave": bool(cortes.chave()), "pasta": str(cortes.PASTA_CORTES), "projetos": cortes.projetos()[::-1]}


def guardar_momento(m):
    with TRAVA:
        DADOS.mkdir(exist_ok=True)
        with open(ARQ_MOMENTOS, "a", encoding="utf-8") as f:
            f.write(json.dumps(m, ensure_ascii=False) + "\n")


def estado_momentos():
    with TRAVA:
        linhas = ARQ_MOMENTOS.read_text(encoding="utf-8").splitlines() if ARQ_MOMENTOS.exists() else []
    return {"canais": {c: v.estado for c, v in VIGIAS.items()},
            "momentos": [json.loads(x) for x in reversed(linhas[-100:])]}


def vigiar(canal):
    if canal not in VIGIAS or not VIGIAS[canal].is_alive():
        VIGIAS[canal] = momentos.Vigia(canal, guardar_momento)
        VIGIAS[canal].start()


def parar(canal):
    v = VIGIAS.pop(canal, None)
    if v:
        v.parar.set()


class Handler(BaseHTTPRequestHandler):
    def responder(self, corpo, tipo="application/json; charset=utf-8", status=200):
        dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        if self.path == "/":
            self.responder((PASTA / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/momentos":
            self.responder(estado_momentos())
        elif self.path == "/api/campanhas":
            self.responder({"coleta": ultima(), "manuais": fontes_manuais()})
        elif self.path == "/api/cortes":
            self.responder(estado_cortes())
        elif self.path.startswith("/cortes/"):
            self.servir_corte(self.path[len("/cortes/"):])
        else:
            self.responder({"erro": "não encontrado"}, status=404)

    def do_POST(self):
        # Só aceita pedidos da própria página (barra outro site de disparar coletas pelo navegador).
        if self.headers.get("X-App") != "cortes":
            return self.responder({"erro": "não permitido"}, status=403)
        if self.path == "/api/coletar":
            return self.responder({"coleta": nova_coleta(), "manuais": fontes_manuais()})
        try:
            corpo = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 10_000)) or b"{}")
            if not isinstance(corpo, dict):
                raise ValueError
        except ValueError:
            return self.responder({"erro": "pedido inválido"}, status=400)
        if self.path.startswith("/api/cortes/"):
            return self.post_cortes(corpo)
        if self.path not in ("/api/vigiar", "/api/parar"):
            return self.responder({"erro": "não encontrado"}, status=404)
        canal = str(corpo.get("canal", "")).strip().lower().lstrip("#")
        if not momentos.CANAL_OK.match(canal):
            return self.responder({"erro": "nome de canal inválido"}, status=400)
        (vigiar if self.path == "/api/vigiar" else parar)(canal)
        self.responder(estado_momentos())

    def post_cortes(self, corpo):
        try:
            if self.path == "/api/cortes/chave":
                cortes.salvar_chave(str(corpo.get("chave", "")))
            elif self.path == "/api/cortes/criar":
                video, campanha = str(corpo.get("video", "")).strip(), corpo.get("campanha")
                if not re.match(r"^https://\S+$", video):
                    return self.responder({"erro": "cole o link https do vídeo"}, status=400)
                # Só conteúdo autorizado: exige a campanha e a confirmação de que o usuário entrou nela.
                if not isinstance(campanha, dict) or not campanha.get("link") or corpo.get("confirmo") is not True:
                    return self.responder({"erro": "escolha a campanha e confirme que entrou nela"}, status=400)
                campanha = {k: campanha.get(k) for k in ("titulo", "criador", "fonte", "link")}
                cortes.criar(video, campanha, str(corpo.get("hashtags", "")), str(corpo.get("pedido", "")).strip())
            elif self.path == "/api/cortes/atualizar":
                cortes.atualizar()
            else:
                return self.responder({"erro": "não encontrado"}, status=404)
        except (RuntimeError, OSError) as e:
            return self.responder({"erro": str(e)}, status=502)
        self.responder(estado_cortes())

    def servir_corte(self, caminho):
        arquivo = (cortes.PASTA_CORTES / urllib.parse.unquote(caminho)).resolve()
        if not arquivo.is_relative_to(cortes.PASTA_CORTES.resolve()) or arquivo.suffix != ".mp4" or not arquivo.is_file():
            return self.responder({"erro": "não encontrado"}, status=404)
        self.responder(arquivo.read_bytes(), "video/mp4")

    def log_message(self, *args):
        pass


def main():
    servidor = ThreadingHTTPServer(("127.0.0.1", PORTA), Handler)
    url = f"http://127.0.0.1:{PORTA}"
    print(f"Campanhas de cortes rodando em {url}  (Ctrl+C para sair)")
    webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
