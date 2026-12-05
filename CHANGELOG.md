# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/); versões seguem [SemVer](https://semver.org/lang/pt-BR/).

## [0.1.0] - 2026-12-04

### Adicionado
- Skill `campanhas-de-cortes`: busca campanhas de cortes abertas, aplica as regras (só conteúdo autorizado, sem política nem apostas) e entrega um resumo em Markdown.
- Coletor `coletar.py` (Python, sem dependências) para Content Rewards, Ssemble, Viewx e Cut.Pro, com descarte de campanhas vencidas e de categorias de política e apostas.
- Empacotamento como plugin do Claude Code, com marketplace próprio.
- Testes unitários com HTML sintético e CI no GitHub Actions.

[0.1.0]: https://github.com/DiegoGDutra/campanhas-de-cortes/releases/tag/v0.1.0
