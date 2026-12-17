# Tucano

[Histórico de alterações](CHANGELOG.md)

[Baixar para Windows](https://github.com/novaisdsgn/upscale/releases/latest/download/Tucano-Setup.exe) · [Site e instruções](https://novaisdsgn.github.io/upscale/) · [Código editável](https://github.com/novaisdsgn/upscale/releases/latest/download/Tucano-Fontes.zip) · [Versões e verificações](https://github.com/novaisdsgn/upscale/releases)

Amplie uma ou várias imagens em 2× ou 3× no Windows 10 ou 11 x64. Após a instalação, as imagens são processadas no seu computador, mesmo sem internet. O uso da fila de prompts é opcional.

A ilustração que deu nome ao Tucano aparece no [site](https://novaisdsgn.github.io/upscale/) em três tamanhos. O programa gerou as duas ampliações no modo Rápido, a partir do mesmo [PNG original](docs/original.png).

Concepção e integração do aplicativo por [Léo Novais](https://www.instagram.com/euleonovais/).

![Ilustração do Tucano](docs/tucano.svg)

## Novidades da versão 1.0.6

Com o menu opcional instalado, clique com o botão direito em uma pasta local e escolha **Tucano - Ampliar imagens da pasta**. Confira a fila antes de ampliar. As subpastas ficam de fora. Para usar apenas parte das imagens quando o Windows ocultar o comando, arraste a seleção para a janela.

Use **Trocar** ou **Limpar** para organizar a fila. Se o processamento parar, retome os itens pendentes. O modo leve pode ajudar em falhas de memória. O histórico local usa identificadores calculados a partir dos arquivos para evitar repetições acidentais. Você pode ampliar de novo de propósito. O botão ao lado do alfinete alterna entre claro e escuro.

## Formatos, falhas e atualizações

O Tucano identifica JPEG, PNG e WebP estáticos pelo conteúdo. Para outros sufixos, arraste os arquivos ou escolha “Todos os arquivos”. Se o formato divergir, a saída recebe a extensão correta em uma nova cópia, mesmo com a substituição ligada.

Quando houver falha, clique em **Ver relatório de erros** e em **Copiar relatório**. Revise o texto antes de colar no Codex ou Antigravity. O relatório fica na memória da janela e identifica arquivos pela posição. Copie antes de iniciar outro lote ou fechar a janela.

A partir da versão 1.0.5, o Tucano consulta a versão estável no GitHub ao abrir. A versão 1.0.7 repete a consulta a cada 30 minutos. O aviso abre a página oficial quando você clica. A instalação é manual. O GitHub recebe o IP da conexão, sem fotos, caminhos, prompts ou relatórios. A ampliação continua disponível offline.

## Qual arquivo escolher

- **Tucano-Setup.exe** instala o programa na sua conta. É a opção para usar sem programar.
- **Tucano-Fontes.zip** contém o código editável, a interface, os testes, o site e as receitas de compilação. Extraia antes de abrir.

Os dois formatos buscam o Real-ESRGAN diretamente do [lançamento oficial](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0) durante a preparação. São 45,5 MB de download para o motor. A integridade do pacote e dos sete arquivos usados é verificada com SHA-256. O processamento de imagens ocorre localmente. A conexão ao Flow é opcional e exige acesso ao serviço pelo navegador.

## Para usar

1. Confira a origem do download. O instalador não é assinado digitalmente. Compare o resultado de `Get-FileHash .\Tucano-Setup.exe -Algorithm SHA256` com SHA256SUMS.txt. Não execute arquivos divergentes.
2. Use uma placa e um driver com Vulkan, [WebView2 Evergreen](https://developer.microsoft.com/microsoft-edge/webview2/#download) e [Visual C++ v14 x64](https://learn.microsoft.com/pt-br/cpp/windows/latest-supported-vc-redist). O instalador avisa quando faltam os componentes Microsoft.
3. Abra o instalador conectado à internet. Leia os termos e escolha as opções de menu e atalho. Para atualizar, feche o aplicativo e as automações e execute o novo instalador. O histórico é preservado. O instalador evita substituir comandos de menu já existentes.
4. Arraste uma ou várias imagens para a área interna do Tucano ou clique em **Selecionar imagens**. Use até 1.000 arquivos JPG, JPEG, PNG ou WebP estáticos da mesma pasta local por arraste. Soltar os arquivos troca a seleção e aguarda o clique em **Ampliar**. Escolha a escala e o modo. Mantenha o ícone de pasta ligado para criar cópias em `upscaled`. Desativá-lo exige confirmação para substituir originais.
5. Clique em Ampliar. No primeiro uso de cada modelo, aguarde o teste automático da GPU. Se a memória livre for insuficiente, feche outros programas e teste um arquivo menor. Se Vulkan falhar, confira a compatibilidade e o driver. Mantenha os originais e avalie os detalhes gerados.

Durante a ampliação, você pode soltar novas imagens ou clicar em **Escolher próximas**. A seleção fica à espera até o lote atual terminar. Confira a escala e clique em **Ampliar** para iniciar o próximo. **Pasta anterior** abre o resultado anterior. Passe o mouse sobre um nome abreviado para vê-lo por inteiro.

### Fila e Flow

O balão no topo ativa Fila e Histórico. Em Adicionar prompts, cole um texto ou vários blocos no formato abaixo.

```text
# Floresta
Folhas grandes em uma manhã de neblina.

# Litoral
Ondas douradas na luz do entardecer.
```

Confira o contador. Nova rodada arquiva a fila anterior. Para usar o [Google Flow](https://flow.google.com/), abra o projeto no navegador. Com a aba do Flow visível, clique em Conectar ao Flow no Tucano e, durante os cinco segundos de contagem, clique no campo de prompt e deixe o ponteiro ali. Confira o foco. Clicar no título da fila substitui a área de transferência e o texto do campo ativo. O aplicativo identifica o navegador e a palavra Flow no título, sem autenticar o domínio. Revise o que foi colado e confirme a geração no próprio Flow. O visto indica colagem. Desligar o balão mantém seus dados locais.

## Para editar

1. Instale [uv](https://docs.astral.sh/uv/getting-started/installation/) ou Python 3.11 de 64 bits com o inicializador py. Use uma pasta local, curta e gravável. O ambiente de referência usa o Python 3.11.16 gerenciado pelo uv.
2. Execute `Preparar.cmd`. O script cria .venv na pasta do projeto, instala as versões de dependências listadas em tools/fila-prompts/release/requirements.txt e verifica o motor. Na primeira execução é preciso internet. A pasta tools/motor não entra no controle de versão. Se ela já existir e falhar na verificação, preserve-a em outro local e repita o preparo.
3. Abra `Iniciar.cmd`. Edite os arquivos em tools/fila-prompts/ui e o código Python em tools. Feche e reabra para carregar as alterações. O perfil da edição em código é separado do perfil instalado.
4. Consulte [Automação](tools/fila-prompts/release/Automacao.md). No código, use `Automacao.cmd schema` ou invoque diretamente `.venv\Scripts\python.exe -E -B tools\fila-prompts\automacao.py schema`. Para automação com dados externos, passe argumentos como lista sem um interpretador de comandos e envie JSON por stdin. O comando prepare-engine só precisa da rede se o motor estiver ausente.
5. Para validar e recompilar, siga [Compilação e testes](BUILD.md).

## Autoria e licenças

O código próprio está sob a [licença MIT](LICENSE). Preserve o aviso de copyright e a licença ao redistribuir o código ou partes substanciais. Os demais componentes continuam sujeitos aos [avisos e termos de seus autores](tools/fila-prompts/release/licenses/CREDITOS.txt). A licença deste repositório não concede direitos sobre marcas de terceiros, seus serviços ou os modelos externos.

O projeto usa [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) e [Real-ESRGAN ncnn Vulkan](https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan). Não há vínculo com o Google. O ícone do tucano abre Sobre e licenças no programa. O site está na pasta docs.


## 1.0.8 · 17/12/2026

Com o menu opcional instalado, use **Tucano Flash** em um arquivo para gerar uma cópia 3× rápida ao lado do original, com sufixo _3x. Para a fila e os ajustes, use **Tucano**. No Explorer do Windows 11, procure em Mostrar mais opções.
