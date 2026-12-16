# Componentes

- O monitor em tools/upscale_adaptativo.py lê o fim da saída de progresso com um segundo descritor. O primeiro continua exclusivo para a escrita do motor. O sinal de atividade, os limites de tempo e a verificação térmica independem do reconhecimento das porcentagens.
- Em ampliar.py, Batch.select valida a seleção do diálogo nativo fora do bloqueio. Com o lote ativo, guarda uma seleção pendente em memória. O fim da execução troca as listas sob o bloqueio de Batch e conserva o resumo e a pasta anterior. A interface em ui/upscale.js ignora respostas de consultas emitidas antes de uma nova seleção, início ou parada.

- docs/index.html exibe original.png, dupla.png ou ampliada.png. site.js troca o arquivo e a escala selecionada. site.css usa um terço, dois terços ou toda a largura do quadro. O processamento é feito antes pelo aplicativo.
- Os nomes públicos e créditos usam Tucano e Léo Novais. O instalador conserva os identificadores internos de perfis, registro e pasta de instalação por compatibilidade com as versões anteriores.

- tools/fila-prompts/fila_flow.pyw reúne HTML, CSS e JavaScript em memória e carrega uma janela WebView2. A ponte expõe uma lista explícita de 21 operações. A função de licenças abre somente a pasta fixa da distribuição.
- Para o arraste, ui/upscale.js recebe eventos na área do documento e envia objetos File via postMessageWithAdditionalObjects. arquivos_webview.py lê os caminhos nativos, usando a interface COM do WebView2 quando o adaptador .NET incluído pelo pywebview 4.4.1 ainda não expõe AdditionalObjects. A janela recebe somente um identificador temporário. accept_drop consome esse identificador e segue pelo mesmo Batch.select usado pelo seletor.
- menu_upscale.py agrupa chamadas do menu de imagens por usuário e pasta em memória local do Windows. O primeiro processo que encontra o lote pronto abre a janela com a seleção. Uma pausa de 0,8 s pode dividir lotes.
- ampliar.py executa um arquivo por vez. tools/upscale_interativo.py trata cores, transparência e publicação de cópias. tools/upscale_adaptativo.py mede recursos, verifica o motor e limita o tempo da inferência. O motor recebe pixels regravados em PNG. tools/temporarios.py administra sessões do motor e do navegador.
- tools/preparar_motor.py baixa o ZIP oficial e extrai apenas o executável e seis arquivos de modelos verificados. O aplicativo compilado e a edição em código leem o mesmo formato de manifesto. O Windows fornece os componentes de execução da Microsoft.
- prompts_io.py e storage.py validam os textos e aplicam importações em SQLite. Uma chave de pedido evita repetição enquanto existir a rodada associada. automacao.py atende a CLI. envio_windows.py cuida da área de transferência e da janela do navegador.
- A fila usa %LOCALAPPDATA%/DesignBRUpscale/prompts/app na instalação e prompts/source no desenvolvimento. A calibração fica em DesignBRUpscale/gpu. A janela não precisa de um servidor HTTP.
