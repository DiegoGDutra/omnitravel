# Campanhas de cortes

[![testes](https://github.com/DiegoGDutra/campanhas-de-cortes/actions/workflows/testes.yml/badge.svg)](https://github.com/DiegoGDutra/campanhas-de-cortes/actions/workflows/testes.yml)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Sem dependências](https://img.shields.io/badge/depend%C3%AAncias-nenhuma-brightgreen)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-lightgrey)](LICENSE)

Plugin para o [Claude Code](https://code.claude.com) que encontra **campanhas de cortes (clipping) abertas**, em que streamers, podcasters e marcas autorizam e pagam clipadores por visualização, e entrega um resumo pronto para você escolher em quais entrar.

> **English:** A Claude Code plugin that finds open, creator-authorized clipping campaigns (streamers and podcasters paying clippers per view) across Brazilian and global platforms, filters out political and gambling content, and returns a daily summary. Docs are in Portuguese.

## Por que existe

Quem vive de cortes precisa olhar todo dia uma dúzia de plataformas (Viewx, Cut.Pro, Content Rewards, Vyro…), cada uma com seu formato, para descobrir o que abriu, quanto paga e quais são as regras. Este projeto faz essa ronda e devolve uma lista única, ordenada por pagamento, com as campanhas novas marcadas.

## O que você recebe

```markdown
# Campanhas de cortes — 2026-12-04

12 campanhas abertas (3 novas). 4 excluídas por política/apostas, 2 por autorização não confirmada.

## 1. Streamer Exemplo — NOVA
- **Plataforma:** Cut.Pro (conteúdo de Kick)
- **Pagamento:** R$ 2,00 por mil views
  - Mínimo de views para receber: 1.000 · Teto por corte: R$ 500
- **Redes aceitas:** TikTok, Reels, Shorts
- **Hashtags / marcação:** texto "kick.com/streamer" legível na tela
- **Prazo:** 2026-12-17
- **Autorização:** campeonato aberto pelo próprio streamer na plataforma
- **Link:** https://…
```

*(exemplo ilustrativo; o formato completo está em [`SKILL.md`](skills/campanhas-de-cortes/SKILL.md))*

## Regras que o projeto segue

- **Só conteúdo autorizado pelo criador.** Campanha sem autorização clara fica de fora.
- **Sem política e sem apostas.** Inclui lives de cassino e cortes que mostrariam patrocínio de casa de aposta.
- **Nada automático em seu nome.** Não posta, não baixa vídeos, não se inscreve em campanhas e não aceita termos. Você escolhe e revisa.
- **Só páginas públicas.** Nenhum login, nenhum contorno de bloqueio.

## Instalação

### Como plugin (recomendado)

Dentro do Claude Code:

```
/plugin marketplace add DiegoGDutra/campanhas-de-cortes
/plugin install campanhas-de-cortes@diegogdutra
```

### Como skill avulsa

Copie a pasta `skills/campanhas-de-cortes` para `~/.claude/skills/` (no Windows, `C:\Users\<você>\.claude\skills\`).

Requisito: Python 3.10+ no PATH. Não há dependências para instalar.

## Uso

Peça em linguagem natural:

> busca as campanhas de cortes de hoje

ou chame a skill direto: `/campanhas-de-cortes:campanhas-de-cortes`.

O resumo também é salvo em `relatorios-cortes/AAAA-MM-DD.md`, e a execução seguinte marca como **NOVA** o que não estava no relatório anterior.

### Só o coletor

O coletor funciona sozinho, fora do Claude:

```bash
python skills/campanhas-de-cortes/coletar.py -o campanhas.json
```

### Todo dia

A skill não se agenda sozinha. Use uma tarefa agendada do Claude (app desktop ou `/schedule`) com o pedido "busca as campanhas de cortes de hoje".

## Fontes

| Fonte | Como é lida |
|---|---|
| Content Rewards (ex-Whop Clips) | coletor |
| Ssemble | coletor |
| Viewx | coletor |
| Cut.Pro | coletor |
| Vyro, Clipou, Real Oficial, Clipei, Clouted, ClipMap | o Claude visita a página |
| Canais de clipadores da Kick | o Claude visita, só com autorização do streamer |

Detalhes e links em [`fontes.md`](skills/campanhas-de-cortes/fontes.md).

## Como funciona

O trabalho mecânico (baixar páginas, extrair campos, descartar vencidas) fica num script Python; o julgamento (autorização, política, apostas, resumo) fica com o Claude. Assim cada execução gasta poucos tokens e as regras sensíveis continuam com quem consegue interpretá-las.

Arquitetura, técnicas de extração e formato do JSON: [`docs/arquitetura.md`](docs/arquitetura.md).

## Estrutura

```
.claude-plugin/
  plugin.json          manifesto do plugin
  marketplace.json     permite instalar direto deste repositório
skills/campanhas-de-cortes/
  SKILL.md             instruções da skill
  coletar.py           coletor (Python, sem dependências)
  fontes.md            fontes e como cada uma é lida
tests/                 testes unitários com HTML sintético
docs/                  documentação técnica
AGENTS.md              instruções para agentes de código (CLAUDE.md aponta para ele)
```

## Desenvolvimento

```bash
python -m unittest discover -s tests -v
```

Os testes não acessam a internet. O CI roda em Python 3.10, 3.12 e 3.13 a cada push. Para adicionar uma fonte, veja [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Roadmap

- [ ] Fazer os cortes via OpusClip ou VideoDB
- [ ] Gerar títulos, legendas e hashtags no padrão de cada campanha
- [ ] Ler Vyro e Clipou pelo coletor

## Licença

[MIT](LICENSE). Projeto independente, sem vínculo com as plataformas citadas.
