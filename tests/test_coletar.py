"""Testes do coletor. Usam HTML sintético: nenhum acesso à internet.

Rodar: python -m unittest discover -s tests -v
"""
import json
import pathlib
import sys
import unittest
from datetime import datetime, timezone
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "skills" / "campanhas-de-cortes"))
import coletar  # noqa: E402

AGORA = datetime(2026, 12, 4, tzinfo=timezone.utc)


def rsc(*objs):
    """Imita o payload do Next.js: JSON com aspas escapadas dentro de uma string JS."""
    corpo = json.dumps(list(objs), ensure_ascii=False).replace('"', '\\"')
    return f'<script>self.__next_f.push([1,"{corpo}"])</script>'


def ld(obj):
    return f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>'


class Utilitarios(unittest.TestCase):
    def test_objetos_acha_json_escapado(self):
        html = rsc({"id": "a", "ratePer1kLabel": "$$1"}, {"outro": 1})
        self.assertEqual(coletar.objetos(html, "ratePer1kLabel"), [{"id": "a", "ratePer1kLabel": "$$1"}])

    def test_jsonld_ignora_bloco_invalido(self):
        html = ld({"@type": "Event"}) + '<script type="application/ld+json">{quebrado</script>'
        self.assertEqual(coletar.jsonld(html), [{"@type": "Event"}])

    def test_dolar_limpa_rotulo(self):
        self.assertEqual(coletar.dolar("⁦$$30K⁩ pool:eyJhbW91bnQ"), "$30K pool")
        self.assertEqual(coletar.dolar(None), "")

    def test_curto_corta_descricao_longa(self):
        self.assertEqual(coletar.curto("  a \n b "), "a b")
        self.assertTrue(coletar.curto("x" * 2000).endswith("…"))

    def test_vencida(self):
        self.assertTrue(coletar.vencida({"prazo": "2026-12-01T00:00:00Z"}, AGORA))
        self.assertFalse(coletar.vencida({"prazo": "2027-01-01T00:00:00Z"}, AGORA))
        self.assertFalse(coletar.vencida({"prazo": "até acabar o orçamento"}, AGORA))
        self.assertFalse(coletar.vencida({"prazo": None}, AGORA))

    def test_categorias(self):
        for fora in ("News & Politics", "Gambling", "Casino", "Poker", "Bet"):
            self.assertTrue(coletar.CATEGORIAS_FORA.search(fora), fora)
        self.assertFalse(coletar.CATEGORIAS_FORA.search("Alphabet Gaming"))
        self.assertTrue(coletar.CATEGORIAS_CRIADOR.search("Interview Podcast"))
        self.assertFalse(coletar.CATEGORIAS_CRIADOR.search("Beauty Brand"))


CR_STREAMER = {
    "id": "c1", "title": "Clipe as lives", "brand": "Streamer X", "category": "Streamer",
    "type": "cpm", "ratePer1kLabel": "$$1.50", "maxPayoutCents": 30000, "availableBudgetRaw": 900.5,
    "platforms": ["tiktok"], "isVerified": True, "requiresApplication": False, "description": "Regras",
}
CR_MARCA = dict(CR_STREAMER, id="c2", category="Beauty Brand")


class Fontes(unittest.TestCase):
    def test_content_rewards_pagina_e_filtra_categoria(self):
        paginas = {1: rsc(CR_STREAMER, CR_MARCA), 2: rsc(CR_STREAMER), 3: ""}
        with mock.patch.object(coletar, "baixar", lambda url: paginas[int(url.rsplit("=", 1)[1])]):
            out = coletar.content_rewards()
        self.assertEqual(len(out), 1)
        c = out[0]
        self.assertEqual(c["pagamento"], "$1.50 por mil views; teto por corte US$ 300.00")
        self.assertEqual(c["link"], "https://contentrewards.com/c/campaigns/c1")
        self.assertEqual(c["autorizacao"], "marca verificada")

    def test_ssemble_ignora_espelho_do_whop(self):
        proprio = {"title": "T", "creatorName": "C", "pricePerViewCents": 100, "totalBudgetCents": 15000,
                   "budgetSpentCents": 5000, "payerRelation": "owner", "status": "active"}
        whop = dict(proprio, source="whop")
        with mock.patch.object(coletar, "baixar", return_value=rsc(proprio, whop)):
            out = coletar.ssemble()
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["pagamento"], "US$ 1.00 por mil views")
        self.assertEqual(out[0]["orcamento"], "US$ 100.00 restantes")

    def test_viewx_le_lista_e_detalhe(self):
        lista = ld({"@type": "ItemList", "itemListElement": [{"url": "https://viewx.com.br/campanhas/a"}]})
        detalhe = ld({"@type": "Event", "name": "Campeonato A", "description": "Prêmio R$ 1.000",
                      "endDate": "2027-01-01T00:00:00Z", "organizer": {"name": "Criador A"}})
        with mock.patch.object(coletar, "baixar", lambda url: lista if url.endswith("/campanhas") else detalhe):
            out = coletar.viewx()
        self.assertEqual(out[0]["titulo"], "Campeonato A")
        self.assertEqual(out[0]["criador"], "Criador A")
        self.assertEqual(out[0]["link"], "https://viewx.com.br/campanhas/a")


class Coletar(unittest.TestCase):
    def test_fonte_com_erro_nao_derruba_as_outras(self):
        def quebrada():
            raise OSError("fora do ar")

        def boa():
            return [coletar.campanha(titulo="ok", prazo="2027-01-01T00:00:00Z"),
                    coletar.campanha(titulo="vencida", prazo="2026-01-01T00:00:00Z"),
                    coletar.campanha(titulo="aposta", categoria="Gambling")]

        with mock.patch.object(coletar, "FONTES", (quebrada, boa)):
            r = coletar.coletar(AGORA)
        self.assertEqual([c["titulo"] for c in r["campanhas"]], ["ok"])
        self.assertEqual(r["erros"], ["quebrada: fora do ar"])


if __name__ == "__main__":
    unittest.main()
