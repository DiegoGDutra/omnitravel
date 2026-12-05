---
name: campanhas-de-cortes
description: Busca campanhas de cortes (clipping) abertas, em que streamers e podcasters autorizam e pagam clipadores por visualização, e entrega um resumo com criador, plataforma, pagamento, regras de postagem, prazo e link. Use quando o usuário pedir as campanhas de cortes do dia, novas campanhas de clipping, oportunidades para clipadores, ou rodar a busca diária de campanhas.
---

# Campanhas de cortes

Encontrar campanhas de cortes **abertas e autorizadas pelo criador** e entregar um resumo para o usuário escolher. Esta skill só pesquisa e resume.

## Regras fixas

1. **Só conteúdo autorizado.** Inclua a campanha apenas se a autorização do criador estiver clara: campanha publicada pelo próprio criador ou pela equipe dele, ou por uma plataforma de campanhas onde o criador a cadastrou. Canal de clipadores sem anúncio do streamer autorizando = fora. Na dúvida, fora.
2. **Nada de política nem apostas.** Exclua campanhas de candidatos, partidos, governos, eleições ou militância, e de apostas, cassino, slots, "tigrinho", bets, roleta ou cripto-cassino. Isso vale também quando o conteúdo a ser cortado é live de cassino ou o criador é patrocinado por casa de aposta e o corte mostraria isso.
3. **Não postar, não baixar, não se inscrever.** Não publique nada, não baixe vídeos, não aceite termos, não crie conta e não entre em campanha nenhuma. O usuário escolhe as campanhas e revisa os cortes.
4. **Não inventar dados.** Campo que a fonte não informa fica como `não informado`. Nunca estime valor por mil views.

## Passo a passo

1. Rode o coletor, que lê as fontes com listagem pública (Content Rewards, Ssemble, Viewx, Cut.Pro) e já descarta campanhas vencidas:
   `python "${CLAUDE_SKILL_DIR}/coletar.py" -o campanhas.json`
   Use o JSON como base. Fontes que aparecerem em `erros` viram itens de "Fontes não verificadas".
2. Para as demais fontes de [fontes.md](fontes.md) (as marcadas "manual"), visite a página e liste as campanhas abertas. Fonte sem link confirmado: pesquise o site oficial e anote no arquivo. Páginas que exigem login: não entre; registre a fonte em "Fontes não verificadas" com o motivo.
3. Para cada campanha, complete os campos do formato abaixo. A descrição do coletor vem cortada e a Viewx não informa redes nem regras na listagem: abra o link da campanha quando faltar algo, mas só para as que passarem nas regras 1 e 2.
4. Aplique as regras 1 e 2. Guarde as excluídas para a contagem final (sem detalhar).
5. Descarte campanhas encerradas, sem orçamento restante ou com prazo vencido.
6. Junte duplicatas (a mesma campanha listada em mais de uma fonte): uma entrada, todos os links.
7. Se existir um relatório anterior em `relatorios-cortes/` na pasta de trabalho, marque com **NOVA** as campanhas que não estavam nele.
8. Ordene por valor por mil views, do maior para o menor; modelos de pagamento sem CPM vão no fim.
9. Mostre o resumo e salve uma cópia em `relatorios-cortes/AAAA-MM-DD.md` (se não for possível gravar arquivos, só mostre).

## Formato do resumo

```markdown
# Campanhas de cortes — AAAA-MM-DD

X campanhas abertas (Y novas). Z excluídas por política/apostas, W por autorização não confirmada.

## 1. <Streamer/criador> — NOVA
- **Plataforma:** <onde a campanha está> (conteúdo de <Kick/Twitch/YouTube/podcast>)
- **Pagamento:** <R$ ou US$> por mil views | <outro modelo: fixo por corte, por meta etc.>
  - Mínimo de views para receber: <n | não informado> · Teto por corte: <valor | não informado>
  - Orçamento restante: <valor | não informado>
- **Redes aceitas:** <TikTok, Reels, Shorts, X...>
- **Hashtags / marcação:** <#tags obrigatórias; @ a marcar; texto na legenda>
- **Outras regras:** <duração, formato vertical, marca d'água, idioma...>
- **Prazo:** <data | até acabar o orçamento | não informado>
- **Autorização:** <como se sabe que o criador autorizou>
- **Link:** <url>

## Fontes não verificadas
- <fonte>: <motivo — exige login, fora do ar, sem campanhas públicas>
```
