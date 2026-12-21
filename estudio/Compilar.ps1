$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
 $env:CARGO_TARGET_DIR=Join-Path $PSScriptRoot 'target'
 $env:RUSTFLAGS="--remap-path-prefix=$HOME=local"
 cargo build --locked --release --bins
 if($LASTEXITCODE){throw 'Falha ao compilar'}
 $meta=cargo metadata --locked --format-version 1 --filter-platform x86_64-pc-windows-gnu | ConvertFrom-Json
 $pkg=$meta.packages|Where-Object name -eq 'webview2-com-sys'|Select-Object -First 1
 $loader=Join-Path (Split-Path $pkg.manifest_path) 'x64\WebView2Loader.dll'
 if(!(Test-Path -LiteralPath $loader)){throw 'Loader x64 ausente'}
 Copy-Item -LiteralPath $loader -Destination . -Force
 foreach($bin in 'tucano','UpscaleCLI','Comparar'){Copy-Item -LiteralPath "target\release\$bin.exe" -Destination . -Force}
 cargo test --locked --release --lib
 if($LASTEXITCODE){throw 'Falha nos testes'}
}finally{Pop-Location}
