# Contribuindo

## Ambiente

Só precisa de Python 3.10+. Não há dependências.

```bash
git clone https://github.com/DiegoGDutra/campanhas-de-cortes.git
cd campanhas-de-cortes
python -m unittest discover -s tests -v                       # testes, sem internet
python skills/campanhas-de-cortes/coletar.py -o campanhas.json # coleta real
```

## Adicionando uma fonte

1. Confirme que a página lista as campanhas **sem login**. Procure, nesta ordem: JSON-LD (`application/ld+json`), JSON embutido no HTML, HTML puro. Página que só monta com JavaScript fica como fonte manual.
2. Escreva uma função em `coletar.py` que devolva uma lista de `campanha(...)`. Preencha só o que a fonte informa; o resto fica `None`.
3. Adicione a função à tupla `FONTES`.
4. Escreva um teste em `tests/test_coletar.py` com HTML sintético que imite a estrutura da página (veja `rsc()` e `ld()`).
5. Atualize a tabela em `skills/campanhas-de-cortes/fontes.md` e o `CHANGELOG.md`.

## Regras do projeto

Toda contribuição precisa respeitar o que a skill promete:

- **Só páginas públicas.** Nada de login, cookies de sessão ou contorno de bloqueio. Se o site bloqueia acesso automático, a fonte fica manual.
- **Só conteúdo autorizado pelo criador.** Nenhuma funcionalidade para baixar ou repostar vídeos de terceiros.
- **Nada automático em nome do usuário.** O projeto não posta, não se inscreve e não aceita termos.
- **Sem dependências** sem um bom motivo: a skill precisa rodar em qualquer máquina com Python.

## Commits e versões

Mensagens curtas no imperativo (`adiciona fonte X`, `corrige paginação do Content Rewards`). Ao lançar uma versão, atualize `version` em `.claude-plugin/plugin.json` e a seção no `CHANGELOG.md`.
