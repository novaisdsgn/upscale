# Componentes

- O monitor em tools/upscale_adaptativo.py lê o fim da saída de progresso com um segundo descritor. O primeiro continua exclusivo para a escrita do motor. O sinal de atividade, os limites de tempo e a verificação térmica independem do reconhecimento das porcentagens.
- Em ampliar.py, Batch.select valida a seleção do diálogo nativo fora do bloqueio. Com o lote ativo, guarda uma seleção pendente em memória. O fim da execução troca as listas sob o bloqueio de Batch e conserva o resumo e a pasta anterior. A interface em ui/upscale.js ignora respostas de consultas emitidas antes de uma nova seleção, início ou parada.

- docs/index.html exibe original.png, dupla.png ou ampliada.png. site.js troca o arquivo e a escala selecionada. site.css usa um terço, dois terços ou toda a largura do quadro. O processamento é feito antes pelo aplicativo.
- Os nomes públicos e créditos usam Tucano e Léo Novais. O instalador conserva os identificadores internos de perfis, registro e pasta de instalação por compatibilidade com as versões anteriores.

- tools/fila-prompts/fila_flow.pyw reúne HTML, CSS e JavaScript em memória e carrega uma janela WebView2. A ponte expõe uma lista explícita de 23 operações. A função de licenças abre somente a pasta fixa da distribuição.
- diagnostico.py identifica assinaturas e prepara mensagens sem reproduzir exceções livres. Batch escolhe o destino conforme o conteúdo e guarda o relatório do lote em memória. A CLI também inclui report na falha.
- atualizacao.py consulta a última versão pública de novaisdsgn/upscale por HTTPS, sem redirecionamentos, com limites de leitura e tempo de espera. A ponte inicia a consulta assíncrona ao carregar a janela. A página de lançamento tem endereço fixo.
- Para o arraste, ui/upscale.js recebe eventos na área do documento e envia objetos File via postMessageWithAdditionalObjects. arquivos_webview.py lê os caminhos nativos, usando a interface COM do WebView2 quando o adaptador .NET incluído pelo pywebview 4.4.1 ainda não expõe AdditionalObjects. A janela recebe somente um identificador temporário. accept_drop consome esse identificador e segue pelo mesmo Batch.select usado pelo seletor.
- menu_upscale.py agrupa chamadas do menu de imagens por usuário e pasta em memória local do Windows. O primeiro processo que encontra o lote pronto abre a janela com a seleção. Uma pausa de 0,8 s pode dividir lotes.
- ampliar.py executa um arquivo por vez. tools/upscale_interativo.py trata cores, transparência e publicação de cópias. tools/upscale_adaptativo.py mede recursos, verifica o motor e limita o tempo da inferência. O motor recebe pixels regravados em PNG. tools/temporarios.py administra sessões do motor e do navegador.
- tools/preparar_motor.py baixa o ZIP oficial e extrai apenas o executável e seis arquivos de modelos verificados. O aplicativo compilado e a edição em código leem o mesmo formato de manifesto. O Windows fornece os componentes de execução da Microsoft.
- prompts_io.py e storage.py validam os textos e aplicam importações em SQLite. Uma chave de pedido evita repetição enquanto existir a rodada associada. automacao.py atende a CLI. envio_windows.py cuida da área de transferência e da janela do navegador.
- A fila usa %LOCALAPPDATA%/TucanoUpscale/prompts/app na instalação e prompts/source no desenvolvimento. A calibração fica em TucanoUpscale/gpu. A janela não precisa de um servidor HTTP.

## 17/12/2026 · Fila da versão aberta

Menu-Tucano.cmd ativa menu_selecao.py na sessão. O IDropTarget recebe a seleção em uma chamada e menu_upscale.abrir envia JSON por stdin. O registro por usuário oculta o verbo antigo durante o teste. Batch.start usa retry=-1 para pendências ou um índice para uma falha específica e itens pulados. O relatório guarda erros por índice. A opção economico limita processar a blocos de 32 sem regravar a calibração.

## 17/12/2026 · Repetição intencional

historico_ampliacao.py usa SQLite no perfil local TucanoUpscale/ampliacao, separado dos prompts. Armazena SHA-256 da entrada, saída e caminho de destino, dimensões, escala e modelo. Batch verifica o conteúdo no início de cada item, guarda a assinatura dos protegidos e só libera o índice ou grupo confirmado. preparar_recursos reavalia uma falha transitória após 2 s e limita os blocos para imagens grandes.

## 17/12/2026 · Limpeza da fila e modo leve

clear_batch chama Batch.clear sob bloqueio e descarta o token de arraste ao concluir. A interface atualiza a revisão e volta à seleção vazia.

## 17/12/2026 · Temas e seleção

fila_flow.pyw lê Claro no registro do usuário em Software\TucanoUpscale\Interface e inicia a página no tema salvo. definir_tema aceita apenas booleanos. As duas paletas usam variáveis de fila.css.


## 1.0.6 · 17/12/2026

O instalador registra o verbo TucanoPasta por usuário, se livre. Upscale.exe --pasta usa menu_upscale.imagens_da_pasta e entrega a lista diretamente à fila. O receptor de menu_selecao.py fica restrito à versão aberta.


## 1.0.7 · 17/12/2026

setup.nsi confere o registro e o destino do usuário e prepara os binários e o motor antes de chamar o desinstalador anterior. Na mesma pasta, usa o sufixo .novo para preparação e .preservado para sobras. O nome do perfil antigo vem do diretório de instalação reconhecido. A consulta de versões usa o GitHub e intervalo mínimo de 60 segundos no processo.


## 1.0.8 · 17/12/2026

O verbo TucanoAmpliar usa MultiSelectModel Single e --ampliar. fila_flow.pyw despacha Batch(direto=True) antes de criar a janela. O verbo TucanoUpscale mantém --menu e agrega arquivos da mesma pasta.
