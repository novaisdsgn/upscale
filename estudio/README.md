# Tucano Estúdio para Windows x64

[Instalador, fontes e guia de automação](https://github.com/novaisdsgn/upscale/releases/tag/v2.0.0-beta.2) · [Novidades e requisitos](CHANGELOG.md)

O aplicativo fica na pasta estudio desta ramificação. Os arquivos da raiz do repositório continuam descrevendo a versão estável. Este pacote de fontes da beta contém somente a pasta estudio.

## Compilar

Use Rust estável para x86_64-pc-windows-gnu, MinGW com windres e PowerShell 7. Na pasta com Cargo.toml, execute ./Compilar.ps1. Abra ./UpscaleCLI.exe prepare-engine para baixar e verificar o motor. Depois abra ./tucano.exe. Para montar o instalador use o Inno Setup 6 com o idioma Português do Brasil e compile setup.iss.

Consulte Automacao.md para uso via terminal. Para ativar as opções do menu clássico na pasta de instalação, execute ./Menu.ps1 ativar. Antes de remover uma instalação com menu ativado manualmente, execute ./Menu.ps1 remover na mesma pasta. O comparador experimental requer a beta Rust anterior em uma pasta irmã chamada Tucano-Rust e não faz parte do instalador.

Concepção e integração do aplicativo por Léo Novais. Código próprio sob licença MIT. Componentes externos mantêm suas licenças em licenses.
