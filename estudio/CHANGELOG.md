# Tucano 2.0.0 para Windows

[Baixe o instalador](https://github.com/novaisdsgn/upscale/releases/download/v2.0.0/Tucano-Setup.exe) e feche o Tucano antes de atualizar. A instalação principal é substituída no mesmo lugar. Quem usa a versão 1.0.5 ou posterior pode receber o aviso dentro do aplicativo. Na 1.0.4 ou anterior, use o link acima.

## O que mudou

- A nova janela abre sem cobrir os demais programas. Use o alfinete para fixá-la e o botão ao lado para alternar entre claro e escuro.
- Se faltar RAM ou memória de vídeo, clique em **Ver consumo** para consultar até três aplicativos. A consulta é local. Você decide o que fechar.
- A atualização da versão 1 importa a fila de prompts, o histórico de envios, o índice de ampliações e o tema. Os dados de origem ficam preservados. Se usa o Flow, selecione novamente a janela do navegador.
- Os atalhos do Tucano e do Tucano Flash continuam no mesmo caminho. Para ampliar uma imagem em 3×, clique com o botão direito e escolha **Tucano Flash**. No Explorer do Windows 11, procure também em **Mostrar mais opções**.
- O aplicativo agora usa Rust e dispensa Python para funcionar. A ampliação continua local com Real-ESRGAN e Vulkan.

## Antes de instalar

Use Windows 10 ou 11 x64 com WebView2 e placa de vídeo compatível com Vulkan. A instalação baixa o motor e os modelos oficiais e verifica os arquivos. O instalador não tem assinatura digital. Os códigos de verificação estão em SHA256SUMS.txt.

A edição experimental Estúdio Beta 2 tinha instalação separada. Se ela estiver registrada, o instalador interrompe a atualização para preservar os perfis. Os históricos de duas instalações distintas não são mesclados.
