# Arquitetura

O projeto tem duas partes com papéis separados:

| Parte | Arquivo | Faz | Não faz |
|---|---|---|---|
| Coletor | `skills/campanhas-de-cortes/coletar.py` | Lê as fontes com dados estruturados e devolve JSON normalizado | Julgar autorização, resumir, decidir |
| Skill | `skills/campanhas-de-cortes/SKILL.md` | Roda o coletor, visita as fontes manuais, aplica as regras, escreve o resumo | Postar, baixar vídeos, se inscrever em campanhas |

A divisão existe por custo e confiabilidade: o que é mecânico (baixar páginas, extrair campos, descartar vencidas) fica no código, que é rápido e não gasta tokens. O que pede julgamento (o criador autorizou? a campanha é de apostas disfarçada?) fica com o Claude.

## Aplicação local

`app/app.py` sobe um `http.server` em 127.0.0.1:8765 e serve `app/index.html`. Rotas:

| Rota | Faz |
|---|---|
| `GET /` | a página |
| `GET /api/campanhas` | última coleta salva em `dados/` + fontes manuais lidas de `fontes.md` |
| `GET /api/momentos` | canais vigiados e os últimos 100 momentos (de `dados/momentos.jsonl`) |
| `POST /api/vigiar`, `POST /api/parar` | começa ou para de ler o chat de um canal (`{"canal": "nome"}`) |
| `GET /api/cortes` | se há chave do OpusClip salva e os projetos de corte |
| `POST /api/cortes/chave`, `/api/cortes/criar`, `/api/cortes/atualizar` | salva a chave; cria um projeto no OpusClip; busca os cortes dos projetos em andamento |
| `GET /cortes/<projeto>/<arquivo>.mp4` | serve um corte baixado (só `.mp4` dentro de `dados/cortes/`) |
| `POST /api/coletar` | roda `coletar.coletar()`, tira política/apostas pelo texto (`FORA_TEXTO`), marca novas comparando com a coleta anterior, calcula o CPM, ordena e salva em `dados/` |

O `POST` exige o cabeçalho `X-App: cortes`, que só a própria página manda; isso impede que outro site aberto no navegador dispare coletas. Ocultar campanhas fica no `localStorage` do navegador. O app não julga autorização: mostra o sinal que a fonte dá e lembra o usuário de conferir.

### Cortes com o OpusClip

`app/cortes.py` usa a [API oficial do OpusClip](https://help.opus.pro/api-reference/overview.md) com a chave do usuário (`dados/opusclip-chave.txt`, fora do git):

1. `POST /api/clip-projects` com o link do vídeo, o título da campanha e o modelo `ClipAnything` (serve para qualquer tipo de vídeo). O pedido "o que cortar" vira `customPrompt`.
2. A página chama `/api/cortes/atualizar` a cada minuto enquanto houver projeto em andamento. O app consulta `GET /api/exportable-clips?q=findByProjectId`; a API não expõe o andamento, então "tem cortes" = pronto.
3. Pronto: baixa cada `uriForExport` e grava a legenda (título + hashtags do OpusClip + hashtags obrigatórias da campanha, sem repetir) em `dados/cortes/<projeto>/`.

O servidor só cria o projeto se o pedido trouxer a campanha e a confirmação do usuário de que entrou nela. A API de postagem do OpusClip não é usada.

### Detector de momentos

`app/momentos.py` entra no chat IRC da Twitch (`irc.chat.twitch.tv:6667`) como visitante anônimo (`justinfan`), uma thread por canal. Conta as mensagens em janelas de 10 s; uma janela vira momento quando tem pelo menos 3 vezes a média dos últimos 5 minutos e pelo menos 8 mensagens, com 60 s de pausa entre momentos. Os números ficam no topo do arquivo para calibrar. O nome do canal é validado (`CANAL_OK`) antes de ir para o IRC.

Limites: só Twitch (o chat da Kick passa por Pusher e a API da Kick bloqueia bots); o horário é o do relógio, não o tempo do VOD (para isso seria preciso a API da Twitch com chave).

## Fluxo

```mermaid
flowchart LR
    A[Usuário pede o resumo] --> B[coletar.py]
    B -->|JSON| C[Claude aplica as regras]
    D[Fontes manuais<br/>Vyro, Clipou...] --> C
    C --> E[Resumo em Markdown]
    E --> F[relatorios-cortes/AAAA-MM-DD.md]
    F -.->|marca NOVAS na próxima execução| C
```

## Como o coletor extrai os dados

Nenhuma fonte tem API pública documentada, então o coletor usa o que as próprias páginas expõem, sem executar JavaScript:

| Fonte | Técnica | Por quê |
|---|---|---|
| Viewx, Cut.Pro | JSON-LD (`<script type="application/ld+json">`, schema.org `ItemList` e `Event`) | Padrão aberto, feito para ser lido por máquinas; o mais estável |
| Content Rewards, Ssemble | Objetos JSON embutidos no payload do Next.js (RSC) | Os dados já vêm no HTML; basta achar os objetos pela chave (`ratePer1kLabel`, `pricePerViewCents`) |

`objetos(html, chave)` desfaz o escape das aspas e tenta decodificar um objeto JSON a partir de cada `{"`. Fica com os que têm a chave pedida. É tolerante a mudanças de layout: só quebra se o site renomear o campo.

### Regras aplicadas no código

- **Paginação** do Content Rewards: segue `?page=N` até uma página sem campanhas novas (limite de 20).
- **Duplicatas**: o Ssemble espelha campanhas do Content Rewards (`source: "whop"`); essas são ignoradas.
- **Categorias**: no Content Rewards só entram categorias de criadores (`CATEGORIAS_CRIADOR`). Em todas as fontes saem categorias de política e apostas (`CATEGORIAS_FORA`). É um corte grosso: a skill ainda confere cada campanha.
- **Vencidas**: campanha com `prazo` no passado sai.
- **Falhas**: uma fonte fora do ar vai para `erros` e não interrompe as outras.

## Formato da saída

```json
{
  "coletado_em": "2026-12-04T22:00:00+00:00",
  "campanhas": [
    {
      "fonte": "Cut.Pro",
      "titulo": "Jon Vlogs",
      "criador": null,
      "pagamento": null,
      "redes": null,
      "prazo": "2026-12-17T02:59:59.000Z",
      "orcamento": null,
      "autorizacao": null,
      "descricao": "Corte as lives e os vídeos do Jon Vlogs…",
      "link": "https://cut.pro/pt-BR/championships/jon-vlogs-124898791018704896"
    }
  ],
  "erros": []
}
```

| Campo | Conteúdo |
|---|---|
| `fonte` | Plataforma de onde veio |
| `titulo`, `criador` | Nome da campanha e do criador ou marca |
| `pagamento` | Texto pronto, ex.: `$1.50 por mil views; teto por corte US$ 300.00` |
| `redes` | Lista de redes aceitas, quando a fonte informa |
| `prazo` | Data ISO 8601 ou `até acabar o orçamento` |
| `orcamento` | Orçamento restante, quando a fonte informa |
| `autorizacao` | Sinal de autorização que a fonte dá (marca verificada, pagador é o dono do canal) |
| `categoria` | Só nas fontes que categorizam |
| `descricao` | Regras da campanha, cortadas em 800 caracteres |
| `link` | Página da campanha |

`null` = a fonte não informa na listagem. A skill abre o link quando precisa do campo.

## Limites conhecidos

- Raspagem de página pública depende do layout dos sites. Se uma fonte mudar, ela aparece em `erros` ou volta com zero campanhas; os testes não pegam isso porque usam HTML sintético.
- Vyro e Clipou montam a página com JavaScript e ficam como fontes manuais.
- As requisições são sequenciais (cerca de 70 por execução, 15 segundos). É suficiente para uma execução por dia.
