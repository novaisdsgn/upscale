# Tucano para Windows · 2.0.1

[English](README.en.md)

[Novidades](CHANGELOG.md) · [Automação](Automacao.md) · [Download](https://github.com/novaisdsgn/upscale/releases/tag/v2.0.1)

A versão Rust está na pasta estudio da ramificação main. O ZIP de fontes da publicação traz apenas esta pasta. A edição anterior está arquivada em legado-1.x.

## Compilação

Use Rust estável x86_64-pc-windows-gnu, MinGW com windres e PowerShell 7. Execute ./Compilar.ps1. Para testar fora da instalação, execute ./UpscaleCLI.exe prepare-engine e abra ./tucano.exe. Esse modo usa um perfil separado. O instalador usa o nome Upscale.exe para preservar os atalhos existentes.

## Instalador e teste

A compilação do instalador usa Python 3.11+ e o pacote oficial nsis-3.13.zip. O aplicativo instalado não depende de Python.

1. Crie uma pasta de trabalho vazia com nome iniciado por migracao4. Coloque nela o ZIP do NSIS renomeado para nsis-official.zip. O script verifica seu SHA-256.
2. Na subpasta pkg coloque somente tucano.exe renomeado para Upscale.exe, UpscaleCLI.exe, WebView2Loader.dll, hashes.json, Automacao.md e licenses.
3. Execute python release/proof.py com o caminho absoluto da pasta de trabalho. O arquivo testTrue.exe usa o destino isolado. testFalse.exe é o instalador real.
4. Execute python release/test_upgrade.py com o mesmo caminho. Essa rotina usa somente o instalador isolado. A conexão é necessária para baixar o motor do projeto oficial.

Concepção e integração do aplicativo por Léo Novais. Código próprio sob licença MIT. Consulte licenses para os termos dos outros componentes.

Para testar o assistente com os botões reais, instale pywin32 no ambiente de testes e acrescente --normal ao comando de release/test_upgrade.py. Use um diretório novo em cada execução. O teste de remoção continua em modo silencioso.
