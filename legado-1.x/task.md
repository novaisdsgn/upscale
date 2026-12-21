# Operação do projeto

17/12/2026 — Manter as novidades da versão aberta em CHANGELOG.md. Ao publicar, substituir “Em desenvolvimento” pelo número e pela data confirmados da versão.

Publicação 1.0.5 concluída em 16/12/2026. Para falhas na leitura, solicitar o relatório gerado na nova versão antes de fechar a janela ou iniciar outro lote.

Na regressão do botão principal, simule falha com e sem indicador de processamento e confira a transição entre parar e ampliar de novo.

Testar divergências de extensão e conteúdos inválidos no mesmo lote, confirmar as cópias e revisar o relatório. Atualizar VERSION em diagnostico.py nas próximas compilações. Conferir o aviso com versão posterior, versão igual e rede indisponível.

Em 1.0.5, testar o arraste individual e múltiplo na janela. Conferir a preservação da seleção ao rejeitar texto, o estado pronto do próximo lote durante uma ampliação e a linha única em larguras estreitas. Verificar o comando de imagem pelo menu do Windows após atualizar a instalação.

Versão 1.0.5 compilada e testada localmente em 16/12/2026. Manter a versão visível em interface.html, termos, executáveis, instalador, site, guia e tag prevista no BUILD.md em sincronia.

Para conferir a demonstração, amplie docs/original.png em Rápido 2× e 3×. Verifique se as saídas correspondem a docs/dupla.png e docs/ampliada.png. Teste os três botões em tela ampla e estreita, as dúvidas e os links. Ao atualizar a página, renove o ZIP de fontes e a lista de hashes.

Para usar ou alterar o Tucano, siga README.md. A preparação cria o ambiente isolado, instala as dependências e valida o motor. BUILD.md cobre a compilação, o instalador e a configuração do site. Para automação local, use o contrato retornado por schema e o guia em tools/fila-prompts/release/Automacao.md.

A versão 1.0.5 usa o nome Tucano, o símbolo da ave e a paleta verde. Verificações registradas em VALIDACAO.md. Em cada nova versão, conferir se os botões do topo ficam separados na largura mínima, abrir os avisos de licença, executar os testes de regressão e testar a preparação em uma pasta nova. Conferir ainda se o instalador continua sem os modelos embutidos e se a origem oficial mantém os hashes esperados. Não distribuir arquivos pessoais.

## 17/12/2026 · Fila da versão aberta

Para testar a versão aberta com o ambiente preparado, execute Menu-Tucano.cmd na sessão. Para restaurar o registro anterior, execute .venv\Scripts\python.exe -B tools\fila-prompts\menu_selecao.py --remover. Testar o clique após novo login antes de distribuir. Sem inicialização automática, build ou publicação nesta etapa.

## 17/12/2026 · Repetição intencional

Reabrir a versão aberta após alterações. Executar unittest discover no diretório da fila com perfil de teste. Conferir repetição em arquivo renomeado, edição, troca de escala, falha de memória e lote misto. Manter a distribuição anterior até nova autorização.

## 17/12/2026 · Limpeza da fila e modo leve

Ao testar Limpar, conferir cancelamento e confirmação com pendências, relatório e próximo lote. Reabrir a versão aberta para carregar a nova interface.

## 17/12/2026 · Temas e seleção

Atualizados o changelog e o comunicado da versão em teste. Conferir tema, abas opcionais e seleção ao alterar a barra superior.


## 1.0.6 · 17/12/2026

Compilados e testados o executável e o instalador em ambiente isolado. Ao publicar, conferir a versão estável, o site, os quatro arquivos e seus hashes. A prova isolada não grava o menu real.


## 1.0.7 · 17/12/2026

Para atualizar, fechar o aplicativo e usar o instalador diretamente. Verificar versão, atalhos, comando de pasta e acesso à fila após a migração. Na versão aberta, verificar o diretório de dados antes de iniciar uma fila nova.


## 1.0.8 · 17/12/2026

Conferir o registro de TucanoUpscale e TucanoAmpliar após atualizar. Uma seleção múltipla deve oferecer só Tucano entre os dois. Conferir o destino da cópia direta e o título da fila.

17/12/2026 — Correção local do menu 1.0.8. O Explorer via o registro da 1.0.4 e apontava para uma pasta ausente, embora a consulta no Codex mostrasse 1.0.8. Registros do aplicativo e comandos corrigidos na sessão do Explorer. IContextMenu acionado por processo iniciado pelo Explorer em desktop isolado abriu fila com 14 JPGs reais sem ampliar. Conferir sempre a versão pelo Explorer. Menu moderno e seleção de 183 não alterados.


17/12/2026 — Comunicado da 1.0.8 preparado para site e WhatsApp. Distribuir as três artes na ordem numérica, ou o PDF, junto do texto. Não houve envio pelo aplicativo.

17/12/2026 — Tucano Flash é o nome local do atalho direto. Registro do Explorer conferido nas quatro extensões e verbos Tucano Flash e Tucano observados em um JPG. Fonte do instalador ajustada sem recompilar. Menu moderno pendente.

17/12/2026 — Compilação local 1.0.9 com Tucano Flash. 74 testes de código e prova NSIS isolada passaram. Aplicativo/Tucano.exe gerou cópias 3× de JPG, JPEG, PNG e WebP sem janela, preservando originais. Instalador local conferido por SHA-256. Sem instalação real ou publicação desta versão. Menu moderno segue pendente.
