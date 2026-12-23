<img src="docs/marca.svg" width="60" alt="">

# Tucano · Windows

**Português** · [English](README.en.md)

Amplie uma imagem ou uma pasta inteira em **2× ou 3×**. O Tucano usa Real-ESRGAN no seu PC e mantém os arquivos originais. Aceita JPG, PNG e WebP.

[Baixar para Windows](https://github.com/novaisdsgn/upscale/releases/latest/download/Tucano-Setup.exe) · [Galeria interativa](https://novaisdsgn.github.io/upscale/#comparar) · [Notas da versão](CHANGELOG.md) · [Código da versão](https://github.com/novaisdsgn/upscale/releases/latest/download/Tucano-Fontes.zip)

[<img src="docs/original.png" width="420" alt="Ilustração usada para testar a ampliação">](https://novaisdsgn.github.io/upscale/#comparar)

## Primeira ampliação

1. Use Windows 10 ou 11 x64, WebView2 e uma placa de vídeo com Vulkan. O instalador ainda não tem assinatura digital. Confira o [SHA-256](https://github.com/novaisdsgn/upscale/releases/latest/download/SHA256SUMS.txt) com `Get-FileHash .\Tucano-Setup.exe` no PowerShell.
2. Abra o instalador com acesso à internet para preparar o motor. Depois, a ampliação funciona offline.
3. Arraste imagens da mesma pasta para a janela. Escolha a escala e clique em **Ampliar**. Procure as cópias em `upscaled` ao lado dos arquivos originais. Confira detalhes, rostos e textos antes de imprimir.

Para ampliar uma imagem em 3× rápido, ative o menu de imagens na instalação e use o botão direito → **Tucano Flash**. A cópia é salva ao lado da original. No Windows 11, use **Mostrar mais opções**.

Ao atualizar da versão 1, termine a fila e feche o aplicativo. A instalação principal importa os dados anteriores. Uma Beta 2 separada bloqueia a atualização automática para proteger os perfis. Consulte [instalação e dúvidas](https://novaisdsgn.github.io/upscale/#requisitos).

## Resultados e privacidade

Compare as [quatro saídas](https://novaisdsgn.github.io/upscale/#comparar) com a entrada e consulte [tempos, fidelidade e dados brutos](benchmarks/README.md). Os números refletem uma ilustração e uma placa. Ajude a ampliar a cobertura [enviando resultados da sua GPU](https://github.com/novaisdsgn/upscale/issues/new/choose).

A ampliação ocorre no dispositivo. O aplicativo consulta o GitHub para verificar atualizações. A fila opcional de prompts armazena texto localmente sem criptografia. Conectar o Flow envolve um serviço externo. [Aviso legal](https://novaisdsgn.github.io/upscale/#aviso).

## Para quem desenvolve

- [Compilação e testes](estudio/README.md) · [Automação pela CLI](estudio/Automacao.md) · [Guia de contribuição](CONTRIBUTING.md)
- [Como usamos o Codex](MAINTENANCE.md) · [Código atual em Rust](estudio) · [Versão anterior](legado-1.x)

Concepção e integração por Léo Novais. O código próprio usa a [licença MIT](LICENSE). Veja as [licenças dos demais componentes](estudio/licenses).
