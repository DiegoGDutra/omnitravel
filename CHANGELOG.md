# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/); versões seguem [SemVer](https://semver.org/lang/pt-BR/).

## [Não lançado]

### Adicionado
- Aplicação local (`app/`): uma página no navegador que junta coletor, filtro de política e apostas, marcação de campanhas novas, histórico de coletas, filtros (fonte, rede, busca, só novas), ocultar campanhas, lista de fontes manuais e exportação do resumo em Markdown. Só a biblioteca padrão; escuta apenas em 127.0.0.1.
- Seção "Mais pagam agora" com as 5 campanhas abertas de maior valor por mil views.
- Detector de momentos (`app/momentos.py`): lê o chat público de lives da Twitch, sem login, e marca os picos de mensagens com horário e reações mais comuns, para achar o trecho no VOD. Não grava nem baixa vídeo.

## [0.1.0] - 2026-12-04

### Adicionado
- Skill `campanhas-de-cortes`: busca campanhas de cortes abertas, aplica as regras (só conteúdo autorizado, sem política nem apostas) e entrega um resumo em Markdown.
- Coletor `coletar.py` (Python, sem dependências) para Content Rewards, Ssemble, Viewx e Cut.Pro, com descarte de campanhas vencidas e de categorias de política e apostas.
- Empacotamento como plugin do Claude Code, com marketplace próprio.
- Testes unitários com HTML sintético e CI no GitHub Actions.

[0.1.0]: https://github.com/DiegoGDutra/campanhas-de-cortes/releases/tag/v0.1.0
