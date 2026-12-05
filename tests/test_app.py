"""Testes da aplicação local (sem servidor e sem internet).

Rodar: python -m unittest discover -s tests -v
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app"))
import app  # noqa: E402


def c(**k):
    base = dict(fonte="F", titulo="T", criador=None, pagamento=None, descricao=None, categoria=None, link="https://x")
    base.update(k)
    return base


class App(unittest.TestCase):
    def test_cpm(self):
        self.assertEqual(app.cpm("$1.50 por mil views; teto por corte US$ 300.00"), 1.5)
        self.assertEqual(app.cpm("US$ 0.25 por mil views"), 0.25)
        self.assertEqual(app.cpm("R$ 2,00 por mil views"), 2.0)
        self.assertEqual(app.cpm("$1,000.00 por mil views"), 1000.0)
        self.assertIsNone(app.cpm("prêmio dividido por views: $30K pool"))
        self.assertIsNone(app.cpm(None))

    def test_preparar_ordena_marca_e_exclui(self):
        anterior = {"campanhas": [c(titulo="velha")]}
        coleta = {"campanhas": [
            c(titulo="velha", pagamento="$1 por mil views"),
            c(titulo="nova", pagamento="$3 por mil views"),
            c(titulo="sem cpm"),
            c(titulo="Live de cassino"),
            c(titulo="x", descricao="corte do candidato a prefeito"),
        ]}
        r = app.preparar(coleta, anterior)
        self.assertEqual([x["titulo"] for x in r["campanhas"]], ["nova", "velha", "sem cpm"])
        self.assertEqual([x["nova"] for x in r["campanhas"]], [True, False, True])
        self.assertEqual(r["excluidas"], 2)

    def test_sem_coleta_anterior_nada_e_nova(self):
        r = app.preparar({"campanhas": [c()]}, None)
        self.assertFalse(r["campanhas"][0]["nova"])

    def test_ssemble_mesmo_link_titulos_diferentes(self):
        r = app.preparar({"campanhas": [c(titulo="B")]}, {"campanhas": [c(titulo="A")]})
        self.assertTrue(r["campanhas"][0]["nova"])

    def test_fontes_manuais(self):
        md = ("| Fonte | Link | Como | Observações |\n|---|---|---|---|\n"
              "| Viewx | https://viewx.com.br | coletor | x |\n| Vyro | https://vyro.com | manual | JS |\n| Clipei | | manual | bloqueia |\n")
        self.assertEqual(app.fontes_manuais(md), [
            {"nome": "Vyro", "link": "https://vyro.com", "obs": "JS"},
            {"nome": "Clipei", "link": None, "obs": "bloqueia"}])

    def test_fontes_manuais_do_repositorio(self):
        self.assertTrue(app.fontes_manuais())


if __name__ == "__main__":
    unittest.main()
