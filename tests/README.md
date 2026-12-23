# Testes do site / Website checks

Na raiz do repositório, use Python 3.11+ em ambiente virtual. O teste abre apenas um servidor local para a pasta docs. Valida as duas páginas, a galeria, os dados de referência, links internos, diálogos, navegação pelo teclado e oito larguras de tela.

From the repository root, use Python 3.11+ in a virtual environment. The test serves docs on loopback only. It checks both pages, the gallery, benchmark values, internal links, dialogs, keyboard controls and eight viewport widths.

```shell
python -m pip install playwright
python -m playwright install chromium
python tests/site.py
```
