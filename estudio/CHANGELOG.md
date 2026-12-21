# Tucano Estúdio 2.0.0 beta 2 · 21/12/2026

O Tucano ganhou uma janela nova e mais controle sobre a fila. Esta versão de teste funciona em paralelo com a 1.0.9 no Windows.

- **Janela livre.** Alterne entre os programas normalmente. Use o alfinete quando quiser deixar o Tucano por cima. A barra acompanha o tema claro ou escuro.
- **Ajuda quando falta memória.** Se a fila parar por falta de RAM ou memória de vídeo, clique em **Ver consumo**. Você pode consultar até três aplicativos com janela visível, atualizar a leitura e decidir o que fechar. A consulta é local. O Tucano não fecha outros programas nem inclui seus nomes no relatório.
- **Aplicativo em Rust.** A interface e a fila funcionam sem instalar Python. A ampliação continua com Real-ESRGAN e Vulkan na placa de vídeo.
- **Perfil separado.** A beta começa com preferências próprias e sem importar o histórico da 1.0.9.

## Antes de testar

Baixe **Tucano-Estudio-Setup.exe**. Use Windows 10 ou 11 x64, WebView2 Runtime e uma placa compatível com Vulkan. A preparação inicial baixa o motor e os modelos oficiais do GitHub e verifica os arquivos. Depois, a ampliação é local. Se a preparação falhar, confira a conexão e abra **Preparar motor do Tucano Estúdio** no menu Iniciar.

Teste primeiro em cópias. As versões podem usar a mesma subpasta de saída. Os atalhos de botão direito da instalação antiga continuam apontando para ela. O instalador desta beta não os altera.

## O que medimos

Em uma GT 1030, o motor Eco usado no Estúdio e a beta Rust anterior concluíram 183 imagens em 3× rápido. Cada um pausou uma vez por memória de vídeo. Um script de teste retomou os itens pendentes. O Eco levou 24 min 22 s e a beta anterior levou 20 min 44 s de processamento ativo. O pico conjunto de RAM foi de 291 e 294 MiB, respectivamente. A memória de vídeo dedicada medida nos processos atingiu 59 MiB em ambos.

Foi uma rodada sem a janela, com carga variável no computador. Em 53 pares os arquivos foram idênticos. Nos outros 130 houve diferenças de pixels. O teste não comparou a edição em Python nem demonstrou ganho de qualidade ou velocidade.
