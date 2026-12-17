# Evidências · 16 de dezembro de 2026

GitHub indicou v1.0.5 como versão estável mais recente com quatro anexos. Instalador baixado pelo endereço público de releases/latest com SHA-256 305e6494170f4e351baa880c453bbe936dad58e65f8a70bea6327ae4c5a4573b, igual ao local. GitHub Pages exibiu 1.0.5.

1.0.5 local · Reproduzido texto coral após falha simulada sem busy. Após ajuste, Edge em 320, 410 e 480 px mostrou texto #092f26 em repouso e sob o mouse, sem transbordamento ao focar. Testada alternância com processamento ativo e inativo. Prova isolada do instalador passou com 97 arquivos.

## Tucano 1.0.5

56 testes passaram. A prova isolada do instalador conferiu 97 arquivos. Em Rápido 2×, a CLI compilada processou quatro arquivos de teste de 96 × 96 em 192 × 192, incluindo PNG nomeado JPG, WebP nomeado JPEG, PNG com sufixo arbitrário e JPEG sem extensão. Conferidos formato, canal alfa quando presente e hashes dos originais. O mesmo lote identificou arquivo vazio, JPEG truncado e GIF sem suporte.

O executável abriu o relatório de um arquivo vazio no WebView2. No Edge, a cópia foi verificada interceptando o evento de área de transferência e o aviso foi simulado em três larguras. A API pública retornou 1.0.4 quando consultada com versão de teste 1.0.3. Testes com respostas simuladas cobriram rede indisponível, pré-lançamentos, versões iguais e superiores. O relatório cobre erros tratados pelo aplicativo, sem garantia em encerramento abrupto. A prova não usou a imagem da pessoa que relatou o problema.

## Tucano 1.0.4

Passaram 50 testes em ambiente preparado. As novas verificações cobrem o identificador de uso único, caminhos inválidos, quantidade de entradas e lote pendente. O executável recebeu via arraste do Windows uma imagem PNG e depois duas, incluindo um nome longo com acento e espaços. O teste nativo do arquivo inválido perdeu o alvo. A repetição com eventos de arraste enviados ao WebView2 em ambiente de teste confirmou o aviso ao soltar texto e a preservação da seleção. Durante uma ampliação, duas imagens soltas ficaram prontas para o próximo lote, sem início automático.

No Edge, foram conferidas as áreas do cabeçalho, lista, botão, configurações e fundo em 320, 390 e 480 px. No Windows, a prova do instalador verificou 97 arquivos. A atualização local preservou os atalhos e as associações. O comando do menu de PNG abriu o Tucano instalado com um arquivo de teste selecionado. Permanecem os avisos de compilação das tabelas opcionais do pycparser e o instalador sem assinatura digital. Não houve publicação externa.

## Tucano 1.0.3

Reproduzido o estado de 0 de 1 em processamento com troca indisponível no 1.0.2. A imagem concluiu, o problema era a falta de progresso parcial e o bloqueio da escolha durante a execução. Os novos testes falharam na versão anterior e passaram com a mudança. Foram 48 testes em ambiente preparado com o motor. A prova isolada do instalador final conferiu 97 arquivos e preservou um arquivo externo.

No executável 1.0.3 com WebView2, o seletor carregou uma cópia de um JPG de 896 × 1200. Durante Normal 3×, o seletor abriu novamente e recebeu um PNG. O percentual avançou de 6% até 98% nas amostras da janela. O JPG foi decodificado em 2688 × 3600 e o PNG ficou pronto para iniciar manualmente. Não houve substituição do JPG de origem. Na verificação do Edge, as linhas em espera, em andamento, concluídas e com erro ficaram em uma linha com nomes truncados em nove larguras de 320 a 510 px.

Na atualização local autorizada foram trocados oito arquivos depois de conferir os 97 da versão anterior. Conferidos os comandos de JPG, JPEG, PNG e WebP. A execução do comando registrado no Windows com um JPG abriu o aplicativo instalado com o arquivo selecionado. Não houve publicação externa.

## Tucano 1.0.2

Windows x64, Python 3.11.16 e PyInstaller 6.22.3. Passaram os 46 testes, a verificação de sintaxe do JavaScript e a conferência dos avisos de dependências. A compilação apontou dois imports de tabelas de pycparser ausentes. A interface abriu em perfil de teste com WebView2 e o processamento dos dois tamanhos foi concluído. Os metadados do instalador e do aplicativo indicaram 1.0.2 e Léo Novais.

A prova isolada do instalador conferiu 97 arquivos, a preparação do motor oficial, a proteção de pasta ocupada e a preservação de um arquivo alheio. A cópia para uso local reutilizou sete componentes da instalação existente após conferir os hashes. O instalador e o ZIP de fontes não incluem esses componentes. A instalação real do usuário e os atalhos foram preservados. Não houve teste de atualização no perfil real, registro de atalhos ou assinatura digital.

A CLI compilada no modo Rápido processou o mesmo PNG de 1080 × 960 em 2160 × 1920 e 3240 × 2880. No Edge, as larguras 320, 390, 840, 1024, 1280 e 1370 px passaram na verificação dos três tamanhos proporcionais, dimensões naturais, ausência de filtros, teclado ou toque emulado, requisitos, dúvidas, links locais e largura da página. Inspeção visual do site em telas larga e estreita. Sem publicação.

## Histórico anterior à versão 1.0.2

Os registros abaixo descrevem a demonstração antiga, substituída na versão 1.0.2.

## Realce opcional e autoria no site

No Edge, nos três enquadramentos a 320 e 1370 px, a comparação de capturas com o realce ligado e desligado mostrou variação na ampliação e nenhuma diferença no interior da área original, excluindo moldura e divisória. O controle respondeu por teclado, toque emulado e mouse. A página local abriu os dois arquivos em abas separadas. Em servidor HTTP de teste, ambos os downloads foram idênticos aos PNGs de origem.

Nas seis larguras de 320 a 1370 px, o site manteve apenas um crédito pessoal no rodapé, com destino para o Instagram. Os controles do comparador passaram nos testes sem erros de console ou excesso de largura. Conferidos visualmente o rodapé e os recortes em tela estreita e ampla. A alteração se limita ao site e à documentação da distribuição.

## Revisão do site após a primeira demonstração

O site passou a usar Normal 3×. A entrada original de 180 × 160 tem SHA-256 `a1ab7bf6202d39b1412f6254c3c3ade8b0769ed307321600b4cebaf64d5433fa`. O PNG do site e a saída de 540 × 480 do Tucano tiveram o mesmo SHA-256 `f6e0c403a359cb7306227cd291912e978027669a8ce36dec1bb9b6bb8dd90046`.

Nesta ilustração, a diferença absoluta média dos canais RGB em relação ao SVG renderizado em 540 × 480 no Edge foi 2,675 em Rápido e 2,366 em Normal, na escala de 0 a 255. No recorte do olho, de (130, 138) até (229, 258) com limite final exclusivo, foi 7,888 e 6,809 respectivamente. A medida orientou a escolha da demonstração. Não mede qualidade perceptiva geral.

No Edge local, as larguras de 320, 390, 840, 1024, 1280 e 1370 px passaram nos testes de alinhamento dos dois PNGs, três recortes, teclado, arraste, links locais, âncoras, destino do Instagram e ausência de rolagem horizontal. Toque e arraste emulados em 320 e 390 px. Sem erros de console ou de carregamento nesses testes. A inspeção visual incluiu a abertura no computador e os detalhes do olho e do bico. Não houve publicação nem teste em telefone físico.

## Entrega inicial

Tucano 1.0.1 para Windows x64. O ambiente de referência usou Python 3.11.16, pywebview 4.4.1, WebView2 e uma NVIDIA GT 1030. Passaram 46 testes de regressão com os fontes de distribuição. O seletor de imagens, os modelos, a importação, os bloqueios, a preservação de arquivos e a desativação da fila têm cobertura nos testes. O exemplo do guia foi ampliado de 180 × 160 para 540 × 480 pelo motor em Rápido 3×.

A interface foi inspecionada no Edge e o conteúdo carregado no WebView2 com perfil temporário. O balão e o alfinete mantiveram 8 px de separação em nove larguras, de 320 a 520 px. Com escala fracionária, o WebView2 indicou 8 px de margem e cerca de 7,995 px de distância. O diálogo de créditos abriu e fechou e a função de licenças apontou para a pasta correta sob teste com a abertura do Explorer simulada.

A prova do instalador conferiu 97 arquivos e os sete componentes baixados do Real-ESRGAN. A instalação em pasta ocupada foi recusada. A desinstalação em ambiente isolado preservou um arquivo alheio e removeu os modelos. O instalador final não possui assinatura digital. A prova não registra atalhos nem o menu no perfil real. Não houve geração no Flow nem ensaio físico em máquinas AMD ou Intel. Os testes não garantem compatibilidade universal ou ausência de falhas.

## 17/12/2026 · Fila da versão aberta

Menu clássico consultado com 1, 10, 100, 101 e 183 itens. A invocação pelo Windows com receptor ativo abriu 183 JPGs na mesma janela. RustyFiles mostrou Tucano na primeira camada com 183 selecionados, sem comprovação do clique final por ele. 61 testes passaram, incluindo interrupção simulada no item 7 e preservação dos seis prontos. Edge em 320, 410 e 480 px confirmou os três comandos com ponte simulada. GPU real ampliou uma amostra de 96 × 96 para 288 × 288 no modo econômico. Não processado o lote inteiro com a GPU.

## 17/12/2026 · Repetição intencional

68 testes passaram em perfil isolado. GPU real com 96 × 96 → 192 × 192. Nova fila pulou cópia intacta. Após renomear o resultado, houve proteção por conteúdo e repetição explícita até 384 × 384, preservando as duas entradas. Edge em 320, 410 e 480 px com ponte simulada conferiu cancelamento e autorização individual e coletiva. Leitura da pasta do lote identificou seis possíveis cópias de 3×. Limiares de 25 e 50 MP testados com recursos simulados. Sem build ou publicação.

17/12/2026 — Conferidos o link local do README para CHANGELOG.md, as seções da versão aberta e da 1.0.5 e a correspondência com as evidências de testes acima. Alteração apenas documental.

## 17/12/2026 · Limpeza da fila e modo leve

69 testes passaram em perfil isolado. No Edge, com ponte simulada e 183 itens, foram verificados Limpar, cancelamento, descarte do relatório e a visibilidade das ações em 320, 410 e 480 px. Conferidos os textos e a disposição do modo leve. Sem novo executável.

## 17/12/2026 · Temas e seleção

70 testes passaram. Alternância e persistência conferidas em chave isolada de teste do Windows. Edge em 11 larguras de 320 a 640 px com dados de demonstração e ponte simulada. Após ajuste dos contadores, o cabeçalho, a seleção e os controles não transbordaram. PDF de três páginas renderizado e inspecionado.


## 1.0.6 · 17/12/2026

71 testes passaram. Conferida a janela compilada via --pasta com 183 JPGs de teste. A CLI empacotada ampliou 96 × 96 para 192 × 192 em modo rápido com o motor local. A prova isolada do instalador conferiu 97 arquivos, proteção do destino e preservação de arquivo extra. Menu instalado não exercitado. Site local conferido em Edge a 390 e 1280 px, sem estouro horizontal ou erro de página ao trocar as duas prévias.


## 1.0.7 · 17/12/2026

71 testes passaram. Prova NSIS com instalação limpa, pasta desconhecida recusada, atualização sobre a mesma versão, arquivo extra preservado e desinstalação. No computador de uso, 1.0.4 → 1.0.7, quatro arquivos de prompts com hashes iguais após complemento manual da migração. CLI reconheceu os três modelos. Teste simulado do aviso em JavaScript cobriu dispensa e versão posterior. Consulta real simulando cliente 1.0.5 detectou 1.0.6. Rodapé conferido no Edge a 390 e 1280 px.


## 1.0.8 · 17/12/2026

Teste real de JPG, PNG e WebP em 3× sem janela, de 104 × 120 para 312 × 360. Menu clássico acionado com um JPG e depois 14 JPGs em desktop isolado, gerando uma cópia e uma fila de 14 com título v1.0.8. RustyFiles exibiu Ampliar e Tucano no primeiro menu para um JPG. Clique com 14 no RustyFiles não verificado. Rodapé local inspecionado em 390 e 1280 px.

17/12/2026 — Correção local do menu 1.0.8. O Explorer via o registro da 1.0.4 e apontava para uma pasta ausente, embora a consulta no Codex mostrasse 1.0.8. Registros do aplicativo e comandos corrigidos na sessão do Explorer. IContextMenu acionado por processo iniciado pelo Explorer em desktop isolado abriu fila com 14 JPGs reais sem ampliar. Conferir sempre a versão pelo Explorer. Menu moderno e seleção de 183 não alterados.


17/12/2026 — Comunicado 1.0.8. Inspeção local em Edge com 390 e 1280 px, troca de tema, foco do link de salto e largura sem transbordamento. Artes de 1080 × 1350 conferidas, PDF com três páginas e ZIP íntegro.

17/12/2026 — Tucano Flash é o nome local do atalho direto. Registro do Explorer conferido nas quatro extensões e verbos Tucano Flash e Tucano observados em um JPG. Fonte do instalador ajustada sem recompilar. Menu moderno pendente.

17/12/2026 — Compilação local 1.0.9 com Tucano Flash. 74 testes de código e prova NSIS isolada passaram. Aplicativo/Tucano.exe gerou cópias 3× de JPG, JPEG, PNG e WebP sem janela, preservando originais. Instalador local conferido por SHA-256. Sem instalação real ou publicação desta versão. Menu moderno segue pendente.
