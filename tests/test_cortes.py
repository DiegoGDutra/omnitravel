"""Testes da integração com o OpusClip. A API é simulada: nenhum acesso à internet.

Rodar: python -m unittest discover -s tests -v
"""
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app"))
import cortes  # noqa: E402

CAMPANHA = {"titulo": "TCG.nl Pokémon Clipping", "criador": "TCG.nl", "fonte": "Content Rewards", "link": "https://x"}


class Cortes(unittest.TestCase):
    def setUp(self):
        tmp = pathlib.Path(tempfile.mkdtemp())
        self.patches = [mock.patch.object(cortes, n, tmp / v) for n, v in
                        (("DADOS", ""), ("ARQ_CHAVE", "chave.txt"), ("ARQ_PROJETOS", "projetos.json"), ("PASTA_CORTES", "cortes"))]
        for p in self.patches:
            p.start()
        self.tmp = tmp

    def tearDown(self):
        for p in self.patches:
            p.stop()

    def test_corpo_projeto(self):
        c = cortes.corpo_projeto("https://youtu.be/a", "T" * 200, "cartas raras")
        self.assertEqual(c["videoUrl"], "https://youtu.be/a")
        self.assertEqual(len(c["uploadedVideoAttr"]["title"]), 100)
        self.assertEqual(c["curationPref"], {"model": "ClipAnything", "genre": "Auto", "customPrompt": "cartas raras"})
        self.assertNotIn("customPrompt", cortes.corpo_projeto("https://youtu.be/a", "T", "")["curationPref"])

    def test_legenda_junta_sem_repetir(self):
        clipe = {"title": "Carta rara!", "hashtags": "#Pokemon #TCGNL #cards"}
        self.assertEqual(cortes.legenda(clipe, "#tcgnl @tcg.nl"), "Carta rara!\n\n#tcgnl @tcg.nl #Pokemon #cards")

    def test_nome_seguro(self):
        self.assertEqual(cortes.nome_seguro("../../etc/passwd"), "etc-passwd")
        self.assertEqual(cortes.nome_seguro(None), "corte")

    def test_criar_exige_chave(self):
        with self.assertRaises(RuntimeError):
            cortes.criar("https://youtu.be/a", CAMPANHA, "", "")

    def test_criar_e_atualizar(self):
        cortes.salvar_chave("  segredo \n")
        self.assertEqual(cortes.chave(), "segredo")
        with mock.patch.object(cortes, "pedir", return_value={"id": "P1"}) as pedir:
            cortes.criar("https://youtu.be/a", CAMPANHA, "#tcgnl", "")
        self.assertEqual(pedir.call_args.args[:2], ("POST", "/clip-projects"))
        self.assertEqual(cortes.projetos()[0]["status"], "processando")

        with mock.patch.object(cortes, "pedir", return_value=[]):
            cortes.atualizar()
        self.assertEqual(cortes.projetos()[0]["status"], "processando")

        clipe = {"title": "Carta rara", "hashtags": "#pokemon", "durationMs": 31500, "uriForExport": "https://cdn/c.mp4"}
        with mock.patch.object(cortes, "pedir", return_value=[clipe]), \
                mock.patch.object(cortes.urllib.request, "urlretrieve") as baixar:
            cortes.atualizar()
        p = cortes.projetos()[0]
        self.assertEqual(p["status"], "pronto")
        self.assertEqual(p["cortes"], [{"arquivo": "P1/01-Carta-rara.mp4", "titulo": "Carta rara", "duracao": 32,
                                        "legenda": "Carta rara\n\n#tcgnl #pokemon"}])
        self.assertEqual(baixar.call_args.args, ("https://cdn/c.mp4", self.tmp / "cortes" / "P1" / "01-Carta-rara.mp4"))
        self.assertEqual((self.tmp / "cortes" / "P1" / "01-Carta-rara.txt").read_text(encoding="utf-8"), p["cortes"][0]["legenda"])

    def test_erro_da_api_fica_no_projeto(self):
        cortes.salvar_projetos([{"id": "P1", "status": "processando", "cortes": [], "hashtags": ""}])
        with mock.patch.object(cortes, "pedir", side_effect=RuntimeError("OpusClip respondeu 401")):
            cortes.atualizar()
        self.assertEqual(cortes.projetos()[0]["erro"], "OpusClip respondeu 401")


if __name__ == "__main__":
    unittest.main()
