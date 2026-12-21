# Tucano — Histórico de alterações

## 2.0.1 · 21/12/2026

Se a instalação da 2.0.0 parou com o aviso “Não foi possível importar os dados”, feche o instalador anterior e o Tucano. Baixe **Tucano-Setup.exe** desta versão e abra o arquivo normalmente. Não é preciso desinstalar o programa nem apagar o histórico.

- Quando a instalação e o perfil confirmam que a migração já ocorreu, o instalador mantém os dados atuais e pula a importação.
- Se a conversão ainda for necessária, ela ocorre antes da troca de pastas. Em caso de falha, o instalador distingue problemas de acesso, arquivos ausentes e erros de leitura do banco.
- Se o Windows bloquear a troca por alguns instantes, o instalador tenta novamente.

O Estúdio Beta 2 instalado separadamente continua exigindo tratamento à parte. A atualização interrompe a operação para preservar os perfis.

## 2.0.0 · 21/12/2026

[Baixe o instalador](https://github.com/novaisdsgn/upscale/releases/download/v2.0.0/Tucano-Setup.exe) e feche o Tucano antes de atualizar. A instalação principal é substituída no mesmo lugar. Quem usa a versão 1.0.5 ou posterior pode receber o aviso dentro do aplicativo. Na 1.0.4 ou anterior, use o link acima.

### O que mudou

- A nova janela abre sem cobrir os demais programas. Use o alfinete para fixá-la e o botão ao lado para alternar entre claro e escuro.
- Se faltar RAM ou memória de vídeo, clique em **Ver consumo** para consultar até três aplicativos. A consulta é local. Você decide o que fechar.
- A atualização da versão 1 importa a fila de prompts, o histórico de envios, o índice de ampliações e o tema. Os dados de origem ficam preservados. Se usa o Flow, selecione novamente a janela do navegador.
- Os atalhos do Tucano e do Tucano Flash continuam no mesmo caminho. Para ampliar uma imagem em 3×, clique com o botão direito e escolha **Tucano Flash**. No Explorer do Windows 11, procure também em **Mostrar mais opções**.
- O aplicativo agora usa Rust e dispensa Python para funcionar. A ampliação continua local com Real-ESRGAN e Vulkan.

### Antes de instalar

Use Windows 10 ou 11 x64 com WebView2 e placa de vídeo compatível com Vulkan. A instalação baixa o motor e os modelos oficiais e verifica os arquivos. O instalador não tem assinatura digital. Os códigos de verificação estão em SHA256SUMS.txt.

A edição experimental Estúdio Beta 2 tinha instalação separada. Se ela estiver registrada, o instalador interrompe a atualização para preservar os perfis. Os históricos de duas instalações distintas não são mesclados.

## 1.0.9 · 17/12/2026

- O atalho **Ampliar** agora se chama **Tucano Flash**. Clique com o botão direito em um JPG, JPEG, PNG ou WebP para criar uma cópia em 3× rápido ao lado da original, com o sufixo _3x.
- No Explorer do Windows 11, abra **Mostrar mais opções**. Para escolher a escala ou trabalhar com várias imagens, use **Tucano**. Se o menu sumir em seleções grandes, arraste os arquivos para a janela.

## 1.0.8 · 17/12/2026

- **Ampliar** no botão direito de um JPG, JPEG, PNG ou WebP cria uma cópia em 3× rápido na mesma pasta, como foto_3x.jpg. Se a cópia existir, o Tucano avisa e preserva os arquivos.
- **Tucano** abre a fila para conferir as imagens e escolher opções. No Windows 11, consulte também **Mostrar mais opções**. O menu experimental das fontes evita tomar o lugar do aplicativo instalado.
- A barra de título mostra a versão. O guia de automação voltou ao rodapé do site.

## 1.0.7 · 17/12/2026

- Feche o Tucano e execute o instalador. Ele prepara o motor antes de substituir a instalação reconhecida. O instalador mantém as escolhas de menu e atalho e preserva arquivos extras.
- As pastas passam a usar TucanoUpscale. Automações que usam um caminho fixo precisam apontar para o novo local. Se o Windows apresentar dois perfis, confira os dados antes de continuar.
- O Tucano consulta as versões estáveis no GitHub ao abrir e a cada 30 minutos. Dispensar o aviso vale para essa versão durante a sessão. O download e a instalação continuam sob seu controle.
- A versão 1.0.4 não tem aviso de atualização. Para atualizar, baixe [Tucano-Setup.exe](https://github.com/novaisdsgn/upscale/releases/latest/download/Tucano-Setup.exe).

## 1.0.6 · 17/12/2026

[Baixar a versão para Windows](https://github.com/novaisdsgn/upscale/releases/tag/v1.0.6)

### Interface

- **Modo claro** ao lado de Fixar. O sol ativa o tema claro e a lua volta ao escuro. O Tucano lembra a escolha neste computador.
- **Trocar** substitui a seleção atual. O botão mantém o ícone de imagem mesmo em janelas estreitas.
- **Limpar** esvazia a fila sem apagar imagens ou o histórico de ampliações. Se houver pendências ou um relatório, o Tucano pede confirmação.

### Fila e retomada

- No instalador, o comando **Tucano - Ampliar imagens da pasta** carrega todos os JPG, PNG e WebP da pasta local, sem incluir subpastas. Se o menu de arquivos sumir em seleções grandes, arraste a seleção para o Tucano. O Tucano continua ampliando uma imagem por vez.
- **Retomar fila** tenta novamente os arquivos com erro e continua os pendentes, sem repetir os concluídos. A retomada vale para a fila na janela atual.
- A seta **↻** na linha de erro tenta novamente aquele arquivo e continua os pendentes. Os demais erros ficam disponíveis para revisão.
- Imagens que ainda não começaram aparecem como **Pendente** após uma interrupção. Se houver um próximo lote, ele aguarda a conclusão do atual.

### Proteção contra repetições

- O Tucano reconhece uma imagem que ele já ampliou, mesmo depois de renomeada, se o conteúdo do arquivo continuar idêntico. O histórico fica no computador e é separado dos prompts.
- Ao selecionar o original com a mesma escala e o mesmo modelo, o Tucano verifica se a cópia registrada continua intacta na pasta de saída. Se estiver, mostra **Cópia pronta** e pula o arquivo.
- Para arquivos anteriores ao histórico, o nome e as dimensões podem indicar uma **Possível cópia** ou **Possível ampliação**. A identificação é aproximada.
- O botão **+** permite repetir um item protegido. **Ampliar protegidas** permite repetir o grupo. Após a confirmação, o Tucano salva novas cópias e preserva os arquivos anteriores.

**Para aumentar ainda mais uma imagem**, selecione o resultado anterior e confirme **Ampliar mesmo assim**. Uma imagem de 1.000 px de largura ampliada em 2× passa para 2.000 px. Aplicar 2× sobre essa cópia produz 4.000 px. Selecionar o original novamente parte dos 1.000 px.

### Recuperação de falhas e uso de memória

- Se faltar memória RAM ou de vídeo, ou a placa estiver quente, o Tucano aguarda dois segundos e verifica os recursos mais uma vez antes de iniciar a ampliação.
- O relatório oferece **Tentar em modo leve** para falhas que admitem uma nova tentativa segura. O Tucano pode reduzir os blocos de processamento ou aguardar até 30 segundos por imagem para que a memória, a placa, o arquivo ou o motor fiquem disponíveis. A fila pode pausar de novo se o problema persistir.
- A partir de 25 megapixels na etapa intermediária, o Tucano usa blocos de até 64 px. A partir de 50 megapixels, usa blocos de 32 px. A escala e o modelo escolhidos são mantidos.
- Se os recursos continuarem insuficientes, a fila pode pausar de novo. Arquivos corrompidos, falta de espaço em disco e problemas de instalação ainda podem exigir intervenção.

### Testes e pendências antes da publicação

- Passaram 71 testes automatizados. Na versão aberta, com o receptor ativo, o menu do Windows abriu uma fila com 183 JPGs. Em uma simulação de falha na sétima imagem, a retomada preservou as seis primeiras.
- Na placa de vídeo real, uma imagem de 96 × 96 passou para 192 × 192. O Tucano reconheceu a cópia renomeada e, após confirmação, gerou outra de 384 × 384.
- O RustyFiles mostrou o comando no primeiro menu com 183 itens selecionados. Ainda falta confirmar a abertura da fila pelo clique nesse programa e o funcionamento após reiniciar o Windows. A inicialização automática não foi ativada.
- Falta testar a ampliação completa de um lote grande e os limites de memória com imagens grandes em diferentes placas de vídeo.

## 1.0.5 · 16/12/2026

- Reconhecimento de JPEG, PNG e WebP pelo conteúdo, mesmo quando a extensão está errada.
- Mensagens de erro mais específicas e relatório que pode ser copiado para pedir suporte.
- Aviso de novas versões no GitHub ao abrir o programa.
- Correção do contraste do botão **Ampliar de novo**.
