---
paths:
  - "src/digimon_optimizer/web/**"
  - "tests/test_web.py"
---
# Site (web/)

- Páginas = `templates/<pagina>.html` renderizadas por `i18n.render(page, lang)` a cada pedido (editar HTML
  não exige reiniciar). Marcadores: `{{chave}}` (texto de `strings.py`), `{{@url:pagina}}`, `{{@lang}}`,
  `{{@img}}` (sufixo `-en` de imagens com texto), `{{@head}}`, `{{@header}}`, `{{@footer}}`.
- Textos: `strings.py`, dicionário `S` com `chave: (português, inglês)`. Chaves `js.*` vão para o navegador
  em `window.I18N` e o JS lê com `t("chave")` sem o prefixo. `test_every_text_key_exists` falha se faltar.
- Mensagens de erro da API nascem em português no núcleo; a tradução é por regex em `i18n._MESSAGES`.
  Mensagem nova do núcleo precisa de linha lá.
- Página nova: modelo em `templates/`, entrada em `PAGES` e `ROUTES` (`i18n.py`), título em `strings.py`,
  link no header/footer se for o caso. As rotas são criadas em `app.py` a partir de `ROUTES`.
- Cache do navegador: CSS e `combo.js` usam `CSS_VERSION` (`i18n.py`); os outros JS têm `?v=N` no template.
  Suba o número quando mudar o arquivo.
- Pasta nova em `static/` → `package-data` no `pyproject.toml` (senão 404 no Render). `tests/test_repo.py` confere.
- `og:image` aponta para o raw.githubusercontent da `main` (o Render free dorme e o WhatsApp desiste).
- Builds salvas ficam no `localStorage` (chave `dbo:builds:<jogo>`).
- Teste: `pytest tests/test_web.py`. Visual: rodar o uvicorn e abrir localhost:8000 (PT em `/pt`).
