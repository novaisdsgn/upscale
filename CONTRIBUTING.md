# Contribua com o Tucano

[English](CONTRIBUTING.en.md) · [Abrir uma issue](https://github.com/novaisdsgn/upscale/issues/new/choose)

Aceitamos contribuições em português e inglês. Uma boa primeira contribuição é conferir a tradução de uma instrução, testar a galeria no celular ou [repetir a medição](benchmarks/README.md) em outra GPU.

## Relatar um problema

Pesquise se já existe uma issue e escolha o modelo adequado. Inclua a versão do Tucano, Windows, GPU, driver, formato, dimensões, escala e modo. Descreva os passos, o resultado esperado e o observado. Use uma imagem pública. Remova nomes de usuário, caminhos, prompts, capturas privadas e credenciais dos anexos. Evite publicar detalhes sensíveis de segurança em uma issue aberta.

## Enviar uma alteração

1. Faça um fork e crie uma branch a partir de `main`. Use `estudio` para o app e `docs` para o site. O código em `legado-1.x` serve como referência histórica.
2. Mantenha a alteração focada. Atualize os dois idiomas, links e textos acessíveis. Preserve originais, dados de perfil e o consentimento para conectar ao Flow.
3. Para o site, execute `python -m http.server 8000 --bind 127.0.0.1 --directory docs`. Teste `/` e `/en.html` em tela estreita e larga. Verifique teclado, troca de idioma, galeria, temas e diálogos. Para o teste automatizado, siga [tests](tests/README.md).
4. Para o app, siga o [guia de compilação](estudio/README.md) e rode `cargo test --locked --release --test flows` em `estudio`. O teste nativo da GPU é opcional e exige o motor preparado. Execute-o com `cargo test --locked --release --test flows native_formats -- --ignored`.
5. Revise `git diff --check`. Abra um pull request com o problema, a solução e os testes realizados. Para a interface, inclua capturas sem dados pessoais. Informe limitações e licenças de novos componentes. Mantenha executáveis, bancos locais e dados privados fora do commit.
