---
name: nova-pagina-ou-texto
description: Adicionar ou mudar página, seção, texto, imagem ou JS do site (FastAPI + templates PT/EN). Use ao mexer em web/templates, web/static, web/strings.py ou rotas de página.
---
# Nova página, seção ou texto no site

Contexto: `.claude/rules/web.md` (carrega sozinho em `web/`). Fluxo de página em `docs/ARCHITECTURE.md`.

## Só texto
1. Ache a chave: `grep -n '"<pedaço do texto>"' src/digimon_optimizer/web/strings.py`.
2. Edite a tupla `(português, inglês)`; os dois idiomas sempre juntos. Nomes do jogo ficam em inglês.
3. Texto usado no JS: chave `js.<nome>` em `strings.py`, lida com `t("<nome>")`.

## Seção ou página nova
1. Modelo em `web/templates/<pagina>.html` com `{{@head}}`, `{{@header}}`, `{{@footer}}`, `{{@lang}}` (copie um existente pequeno, ex. `grind.html`).
2. `web/i18n.py`: entrada em `PAGES` (modelo, chave do título) e em `ROUTES` (endereço EN na raiz e PT em `/pt/...`).
   As rotas são criadas sozinhas em `app.py`. Link no header/footer (`_header`, `_footer`) se for página de navegação.
3. `web/strings.py`: `title.<pagina>`, textos da página e `nav.<pagina>`/`foot.*` se tiver link.
4. JS próprio: `web/static/<pagina>.js` incluído com `?v=1`; API nova em `app.py` com mensagens de erro em
   português + linha em `i18n._MESSAGES` para o inglês.
5. Imagem com texto: versão `-en` no nome e `{{@img}}` no modelo.

## Antes de entregar
- Arquivo em pasta nova de `static/`? Adicione o padrão no `package-data` do `pyproject.toml`.
- Mudou CSS ou `combo.js`: suba `CSS_VERSION` em `i18n.py`. Mudou outro JS: suba o `?v=` no template.
- `pytest tests/test_web.py tests/test_repo.py` (pega chave de texto faltando e arquivo fora do pacote).
- Veja no navegador: `uvicorn digimon_optimizer.web.app:app --reload`, abrir `/` e `/pt/...`, tema claro e escuro e largura de celular.
