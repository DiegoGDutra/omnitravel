"""Testes do detector de momentos. Mensagens sintéticas: nenhum acesso à internet.

Rodar: python -m unittest discover -s tests -v
"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app"))
import momentos  # noqa: E402


def alimentar(d, inicio, fim, por_segundo, texto="oi"):
    """Manda `por_segundo` mensagens a cada segundo de [inicio, fim); devolve os momentos detectados."""
    achados = []
    for s in range(inicio, fim):
        for i in range(por_segundo):
            m = d.mensagem(s + i / max(por_segundo, 1), texto)
            if m:
                achados.append(m)
    return achados


class Detector(unittest.TestCase):
    def test_chat_constante_nao_gera_momento(self):
        self.assertEqual(alimentar(momentos.Detector("c"), 0, 600, 1), [])

    def test_pico_vira_momento(self):
        d = momentos.Detector("c")
        alimentar(d, 0, 120, 1)
        alimentar(d, 120, 130, 5, "KKKKKKKK")
        achados = alimentar(d, 130, 140, 1)
        self.assertEqual(len(achados), 1)
        m = achados[0]
        self.assertEqual((m["canal"], m["mensagens"], m["media"]), ("c", 50, 10.0))
        self.assertEqual(m["amostra"], ["kkk"])
        self.assertEqual(m["horario"], "1970-01-01T00:02:00+00:00")

    def test_pausa_entre_momentos(self):
        d = momentos.Detector("c")
        alimentar(d, 0, 120, 1)
        achados = alimentar(d, 120, 130, 5) + alimentar(d, 130, 140, 1) + alimentar(d, 140, 150, 8) + alimentar(d, 150, 160, 1)
        self.assertEqual(len(achados), 1)

    def test_sem_aquecimento_nao_detecta(self):
        d = momentos.Detector("c")
        alimentar(d, 0, 20, 1)
        self.assertEqual(alimentar(d, 20, 30, 10) + alimentar(d, 30, 40, 1), [])

    def test_chat_pequeno_abaixo_do_minimo(self):
        d = momentos.Detector("c")
        alimentar(d, 0, 120, 0)  # canal quase parado
        for s in range(0, 120, 30):
            d.mensagem(s, "oi")
        achados = [d.mensagem(130 + i, "kkk") for i in range(5)] + [d.mensagem(145, "oi")]
        self.assertEqual([m for m in achados if m], [])

    def test_privmsg_e_canal(self):
        linha = "@badge-info=;color=#FF0000 :fulano!fulano@fulano.tmi.twitch.tv PRIVMSG #canal :que jogada KKKK"
        self.assertEqual(momentos.PRIVMSG.match(linha).group(1), "que jogada KKKK")
        self.assertTrue(momentos.CANAL_OK.match("gaules"))
        self.assertFalse(momentos.CANAL_OK.match("x\r\nPRIVMSG #y :spam"))
        self.assertFalse(momentos.CANAL_OK.match("ab"))


if __name__ == "__main__":
    unittest.main()
