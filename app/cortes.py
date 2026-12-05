"""Cortes com o OpusClip: manda o vídeo da campanha, busca os cortes prontos e monta as legendas.

Usa só a API oficial (https://help.opus.pro/api-reference/overview.md) com a chave do
próprio usuário. Não posta nada: a API de postagem do OpusClip fica de fora de propósito.
Os cortes e as legendas vão para dados/cortes/<projeto>/ para o usuário revisar e postar.
"""
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.opus.pro/api"
DADOS = Path(__file__).resolve().parent.parent / "dados"
ARQ_CHAVE = DADOS / "opusclip-chave.txt"
ARQ_PROJETOS = DADOS / "projetos.json"
PASTA_CORTES = DADOS / "cortes"


def chave():
    return ARQ_CHAVE.read_text(encoding="utf-8").strip() if ARQ_CHAVE.exists() else ""


def salvar_chave(valor):
    DADOS.mkdir(exist_ok=True)
    ARQ_CHAVE.write_text(valor.strip(), encoding="utf-8")


def projetos():
    return json.loads(ARQ_PROJETOS.read_text(encoding="utf-8")) if ARQ_PROJETOS.exists() else []


def salvar_projetos(lista):
    DADOS.mkdir(exist_ok=True)
    ARQ_PROJETOS.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")


def pedir(metodo, caminho, corpo=None):
    req = urllib.request.Request(
        API + caminho, method=metodo,
        data=json.dumps(corpo).encode("utf-8") if corpo is not None else None,
        headers={"Authorization": f"Bearer {chave()}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode("utf-8") or "null")
    except urllib.error.HTTPError as e:
        detalhe = e.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"OpusClip respondeu {e.code}: {detalhe}") from None


def corpo_projeto(video_url, titulo, pedido):
    """Corpo do POST /clip-projects. ClipAnything serve para qualquer tipo de vídeo (não só gente falando)."""
    pref = {"model": "ClipAnything", "genre": "Auto"}
    if pedido:
        pref["customPrompt"] = pedido
    return {"videoUrl": video_url, "uploadedVideoAttr": {"title": titulo[:100]}, "curationPref": pref}


def criar(video_url, campanha, hashtags, pedido):
    if not chave():
        raise RuntimeError("Configure a chave da API do OpusClip primeiro.")
    r = pedir("POST", "/clip-projects", corpo_projeto(video_url, campanha.get("titulo") or "Corte", pedido))
    p = {"id": r["id"], "video": video_url, "campanha": campanha, "hashtags": hashtags,
         "criado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "status": "processando", "cortes": []}
    salvar_projetos(projetos() + [p])
    return p


def legenda(clipe, hashtags_campanha):
    """Título e hashtags que o OpusClip sugere + as hashtags/marcações obrigatórias da campanha, sem repetir."""
    tags = []
    for t in (hashtags_campanha or "").split() + (clipe.get("hashtags") or "").split():
        if t.lower() not in (x.lower() for x in tags):
            tags.append(t)
    return "\n\n".join(x for x in (clipe.get("title"), " ".join(tags)) if x)


def nome_seguro(texto):
    return re.sub(r"[^\w-]+", "-", texto or "corte").strip("-")[:60] or "corte"


def atualizar():
    """Para cada projeto em processamento, busca os cortes; se já saíram, baixa os vídeos e grava as legendas."""
    lista = projetos()
    for p in lista:
        if p["status"] != "processando":
            continue
        try:
            clipes = pedir("GET", f"/exportable-clips?q=findByProjectId&projectId={urllib.parse.quote(p['id'])}&pageSize=50")
        except RuntimeError as e:
            p["erro"] = str(e)
            continue
        if not clipes:
            continue  # ainda processando (a API não expõe o andamento; o painel do OpusClip mostra)
        # ponytail: "tem cortes" = pronto; se o OpusClip liberar cortes aos poucos, usar o webhook de conclusão
        pasta = PASTA_CORTES / nome_seguro(p["id"])
        pasta.mkdir(parents=True, exist_ok=True)
        for i, c in enumerate(clipes, 1):
            base = f"{i:02d}-{nome_seguro(c.get('title'))}"
            if c.get("uriForExport"):
                urllib.request.urlretrieve(c["uriForExport"], pasta / f"{base}.mp4")
            texto = legenda(c, p["hashtags"])
            (pasta / f"{base}.txt").write_text(texto, encoding="utf-8")
            p["cortes"].append({"arquivo": f"{pasta.name}/{base}.mp4", "titulo": c.get("title"),
                                "duracao": round((c.get("durationMs") or 0) / 1000), "legenda": texto})
        p["status"] = "pronto"
        p.pop("erro", None)
    salvar_projetos(lista)
    return lista
