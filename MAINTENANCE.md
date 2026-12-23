# Manutenção com Codex · Maintenance with Codex

## Português

Na atualização do site da versão 2.0.1, o Codex ajudou a criar a galeria, traduzir os guias, executar a CLI localmente e testar as páginas no Chromium. As [amostras](docs/samples) foram processadas pelo Tucano. O [script](benchmarks/run.py) registra o hash da CLI, as três medições por combinação e os resultados de fidelidade. O aplicativo funciona sem uma conta da OpenAI.

Para repetir uma revisão, use uma cópia de trabalho limpa e a amostra pública. Um pedido útil para o Codex é

> Compare as páginas em português e inglês com os dados de benchmarks/results.json. Verifique as quatro combinações, os links de download, as dimensões dos PNGs e a troca de idioma. Informe divergências e cite os arquivos. Preserve os dados de teste e o perfil instalado.

Antes de publicar, revise o diff, confira os números e teste a galeria com teclado e tela estreita. Use dados fictícios em testes de fila. Mantenha imagens privadas, prompts e históricos fora de relatórios públicos. Registre o que foi executado e o que ficou sem teste.

## English

For the 2.0.1 website update, Codex helped build the gallery, translate the guides, run the CLI locally and test the pages in Chromium. Tucano processed the [samples](docs/samples). The [script](benchmarks/run.py) records the CLI hash, three timings per combination and fidelity results. The app works without an OpenAI account.

To repeat a review, use a clean checkout and the public sample. A useful request for Codex is

> Compare the Portuguese and English pages with benchmarks/results.json. Check all four combinations, download links, PNG dimensions and language switching. Report discrepancies with file references. Preserve the recorded data and installed profile.

Before publication, review the diff, check the figures and test the gallery with a keyboard and a narrow viewport. Use synthetic queue data. Keep private images, prompts and history out of public reports. Record which checks ran and which remain untested.
