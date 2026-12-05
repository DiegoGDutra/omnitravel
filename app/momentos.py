"""Detector de momentos: lê o chat público de uma live da Twitch e marca os picos de mensagens.

Só lê. Entra no chat como visitante anônimo (justinfan, sem login), não manda
mensagem, não grava nem baixa vídeo. Só a biblioteca padrão.
"""
import random
import re
import socket
import threading
import time
from collections import Counter, deque
from datetime import datetime, timezone

# Botões de calibragem: ajuste depois de comparar os momentos com o VOD.
JANELA = 10         # segundos por janela de contagem
HISTORICO = 30      # janelas usadas na média (5 min)
MIN_HISTORICO = 6   # janelas de aquecimento antes de detectar (1 min)
FATOR = 3.0         # pico = janela com FATOR vezes a média...
MINIMO = 8          # ...e pelo menos esse tanto de mensagens
PAUSA = 60          # segundos mínimos entre dois momentos do mesmo canal

CANAL_OK = re.compile(r"^[a-z0-9_]{3,25}$")  # nome de canal da Twitch; barra injeção de comandos IRC
PRIVMSG = re.compile(r"^(?:@\S+ )?:\w+!\S+ PRIVMSG #\w+ :(.*)$")


def normal(texto):
    """Agrupa variações da mesma reação: 'KKKKKKK' e 'kkkk' viram 'kkk'."""
    return re.sub(r"(.)\1{2,}", r"\1\1\1", texto.lower().strip())[:60]


class Detector:
    """Conta mensagens por janela e devolve um momento quando uma janela fecha bem acima da média."""

    def __init__(self, canal):
        self.canal = canal
        self.inicio = None
        self.atual = []
        self.hist = deque(maxlen=HISTORICO)
        self.ultimo = None

    def mensagem(self, t, texto):
        if self.inicio is None:
            self.inicio = t
        momento = None
        while t >= self.inicio + JANELA:
            momento = self._fechar() or momento
            self.inicio += JANELA
        self.atual.append(texto)
        return momento

    def _fechar(self):
        n, textos, self.atual = len(self.atual), self.atual, []
        media = sum(self.hist) / len(self.hist) if self.hist else 0
        pronto = len(self.hist) >= MIN_HISTORICO
        self.hist.append(n)
        if not (pronto and n >= MINIMO and n >= FATOR * max(media, 1)):
            return None
        if self.ultimo is not None and self.inicio - self.ultimo < PAUSA:
            return None
        self.ultimo = self.inicio
        return {
            "canal": self.canal,
            "horario": datetime.fromtimestamp(self.inicio, timezone.utc).isoformat(timespec="seconds"),
            "mensagens": n,
            "media": round(media, 1),
            "amostra": [m for m, _ in Counter(normal(x) for x in textos).most_common(3)],
        }


class Vigia(threading.Thread):
    """Fica no chat de um canal até `parar` ser acionado; reconecta se a conexão cair."""

    def __init__(self, canal, ao_detectar):
        super().__init__(daemon=True)
        self.canal, self.ao_detectar = canal, ao_detectar
        self.parar = threading.Event()
        self.detector = Detector(canal)
        self.estado = "conectando"

    def run(self):
        while not self.parar.is_set():
            try:
                self._ler()
            except OSError as e:
                self.estado = f"reconectando ({e})"
                self.parar.wait(15)

    def _ler(self):
        with socket.create_connection(("irc.chat.twitch.tv", 6667), timeout=30) as s:
            s.sendall(f"NICK justinfan{random.randint(10000, 99999)}\r\nJOIN #{self.canal}\r\n".encode())
            s.settimeout(5)  # acorda de tempos em tempos para ver se mandaram parar
            self.estado = "lendo o chat"
            resto = b""
            while not self.parar.is_set():
                try:
                    dados = s.recv(4096)
                except TimeoutError:
                    continue
                if not dados:
                    raise OSError("conexão fechada")
                *linhas, resto = (resto + dados).split(b"\r\n")
                for bruta in linhas:
                    linha = bruta.decode("utf-8", "replace")
                    if linha.startswith("PING"):
                        s.sendall(("PONG" + linha[4:] + "\r\n").encode())
                    elif m := PRIVMSG.match(linha):
                        momento = self.detector.mensagem(time.time(), m.group(1))
                        if momento:
                            self.ao_detectar(momento)
