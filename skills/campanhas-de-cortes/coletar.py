"""Coleta campanhas de cortes abertas das fontes com listagem pública.

Uso: python coletar.py -o campanhas.json   (ou sem -o para imprimir na tela)
Saída: {"coletado_em", "campanhas": [...], "erros": [...]} em JSON (UTF-8).
Só lê páginas públicas; não faz login, não se inscreve, não baixa vídeos.
Requer Python 3.10+ e nenhuma dependência externa.
"""
import argparse
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone

UA = {"User-Agent": "Mozilla/5.0 (campanhas-de-cortes)"}
DESC_MAX = 800  # descrição cortada; a skill abre o link quando precisar da regra inteira
# Content Rewards tem centenas de campanhas de marcas; só entram categorias de criadores.
CATEGORIAS_CRIADOR = re.compile(r"stream|kick|podcast|content creator|influencer|reaction|gaming|gta|minecraft|roblox", re.I)
# Corte grosso por categoria; a skill ainda confere política e apostas campanha por campanha.
CATEGORIAS_FORA = re.compile(r"politic|gambl|casino|poker|\bbet", re.I)
_dec = json.JSONDecoder()


def baixar(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def jsonld(html):
    out = []
    for bloco in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            out.append(json.loads(bloco))
        except ValueError:
            pass
    return out


def objetos(html, chave):
    """Objetos JSON embutidos no payload do Next.js (RSC) que tenham `chave`."""
    t = html.replace('\\"', '"').replace("\\\\", "\\")
    achados = []
    for m in re.finditer(r'\{"', t):
        try:
            o, _ = _dec.raw_decode(t, m.start())
        except ValueError:
            continue
        if isinstance(o, dict) and chave in o:
            achados.append(o)
    return achados


def curto(s):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= DESC_MAX else s[:DESC_MAX] + "…"


def dolar(s):
    # rótulos vêm como "⁦$30K⁩ pool:eyJ..." (marcas de direção + sufixo de tradução)
    s = (s or "").split(":eyJ")[0].replace("$$", "$")
    return s.replace("⁦", "").replace("⁩", "")


def campanha(**k):
    base = dict(fonte=None, titulo=None, criador=None, pagamento=None, redes=None,
                prazo=None, orcamento=None, autorizacao=None, descricao=None, link=None)
    base.update(k)
    return base


def content_rewards():
    vistos, out = set(), []
    for pagina in range(1, 21):
        html = baixar(f"https://contentrewards.com/c/discover/clipping?page={pagina}")
        novos = [o for o in objetos(html, "ratePer1kLabel") + objetos(html, "poolLabel")
                 if "id" in o and o["id"] not in vistos]
        if not novos:
            break
        for o in novos:
            vistos.add(o["id"])
            if not CATEGORIAS_CRIADOR.search(o.get("category") or ""):
                continue
            if o.get("type") == "pool":
                pag = f"prêmio dividido por views: {dolar(o.get('poolLabel'))}"
            else:
                pag = f"{dolar(o.get('ratePer1kLabel'))} por mil views"
            if o.get("maxPayoutCents"):
                pag += f"; teto por corte US$ {o['maxPayoutCents'] / 100:,.2f}"
            out.append(campanha(
                fonte="Content Rewards (Whop Clips)", titulo=o.get("title"), criador=o.get("brand"),
                pagamento=pag, redes=o.get("platforms"), prazo="até acabar o orçamento",
                orcamento=f"US$ {o.get('availableBudgetRaw', 0):,.2f} restantes",
                autorizacao=("marca verificada" if o.get("isVerified") else "não verificada")
                + (", exige inscrição aprovada" if o.get("requiresApplication") else ""),
                categoria=o.get("category"), descricao=curto(o.get("description")),
                link=f"https://contentrewards.com/c/campaigns/{o['id']}"))
    return out


def ssemble():
    # Campanhas "whop" do Ssemble são as mesmas do Content Rewards: ficam de fora.
    html = baixar("https://www.ssemble.com/clip-rewards")
    out = []
    for o in objetos(html, "pricePerViewCents"):
        if o.get("source") == "whop" or o.get("status", "active") != "active":
            continue
        resto = (o.get("totalBudgetCents", 0) - o.get("budgetSpentCents", 0)) / 100
        out.append(campanha(
            fonte="Ssemble", titulo=o.get("title"), criador=o.get("creatorName") or o.get("brand"),
            pagamento=f"US$ {o['pricePerViewCents'] / 100:.2f} por mil views",
            redes=o.get("socialPlatforms"), prazo="até acabar o orçamento",
            orcamento=f"US$ {resto:,.2f} restantes",
            autorizacao=f"pagador: {o.get('payerRelation', 'não informado')}"
            + (f" ({o['channelUrl']})" if o.get("channelUrl") else ""),
            categoria=o.get("category"), descricao=None,
            link="https://www.ssemble.com/clip-rewards"))
    return out


def evento(url):
    for d in jsonld(baixar(url)):
        if d.get("@type") == "Event":
            return d
    return {}


def de_eventos(fonte, urls):
    out = []
    for url in urls:
        e = evento(url)
        org = (e.get("organizer") or {}).get("name")
        out.append(campanha(
            fonte=fonte, titulo=e.get("name"), criador=org,
            prazo=e.get("endDate"), descricao=curto(e.get("description")), link=url))
    return out


def viewx():
    urls = [i["url"] for d in jsonld(baixar("https://viewx.com.br/campanhas"))
            if d.get("@type") == "ItemList" for i in d.get("itemListElement", [])]
    return de_eventos("Viewx", urls)


def cutpro():
    urls = [i["url"] for d in jsonld(baixar("https://cut.pro/pt-BR/championships/discover"))
            if d.get("@type") == "ItemList" for i in d.get("itemListElement", [])
            if (i.get("item") or {}).get("@type") == "Event"]
    return de_eventos("Cut.Pro", urls)


def vencida(c, agora):
    try:
        return datetime.fromisoformat(c["prazo"].replace("Z", "+00:00")) < agora
    except (AttributeError, ValueError):
        return False


FONTES = (content_rewards, ssemble, viewx, cutpro)


def coletar(agora=None):
    agora = agora or datetime.now(timezone.utc)
    campanhas, erros = [], []
    for fonte in FONTES:
        try:
            campanhas += [c for c in fonte() if not vencida(c, agora)
                          and not CATEGORIAS_FORA.search(c.get("categoria") or "")]
        except Exception as e:  # uma fonte fora do ar não derruba as outras
            erros.append(f"{fonte.__name__}: {e}")
    return {"coletado_em": agora.isoformat(timespec="seconds"), "campanhas": campanhas, "erros": erros}


def main(argv=None):
    p = argparse.ArgumentParser(description="Coleta campanhas de cortes abertas e imprime JSON.")
    p.add_argument("-o", "--saida", help="grava o JSON neste arquivo (UTF-8) em vez de imprimir")
    args = p.parse_args(argv)
    texto = json.dumps(coletar(), ensure_ascii=False, indent=1)
    if args.saida:
        with open(args.saida, "w", encoding="utf-8") as f:
            f.write(texto)
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(texto)


if __name__ == "__main__":
    main()
