# Continuidade

17/12/2026 — O README aponta para CHANGELOG.md, que separa a 1.0.5 publicada das mudanças em teste. As evidências detalhadas permanecem em VALIDACAO.md.

Publicada a v1.0.5 em 16/12/2026 a partir de 3937ee6. O site e o download público foram conferidos. O caso original de 33.jpg continua sem diagnóstico conclusivo.

1.0.5 local · Em ui/upscale.js, updateBatch atribui um único estilo ao botão principal. Quando busy vinha ausente, toggle podia acumular danger e accent. Correção conferida no Edge.

1.0.5 preparada em 16/12/2026. Uma extensão errada era motivo de rejeição mesmo com conteúdo válido. Batch agora corrige o destino antes do processamento. A 1.0.4 não consulta o GitHub e precisa ser atualizada manualmente.

Tucano 1.0.4, 16/12/2026. O formulário externo não recebia de modo confiável os arquivos sobre o WebView2. O fluxo usa os objetos de arquivo entregues pelo WebView2, com adaptação em arquivos_webview.py. O teste de arraste nativo no executável confirmou arquivos individuais e múltiplos. Ao atualizar o SDK ou o pywebview, repetir o teste no executável. Preservar o seletor para ambientes sem suporte.

Em 16/12/2026, o 1.0.2 bloqueava o seletor durante o lote e só atualizava a barra ao terminar cada arquivo. O 1.0.3 passou a exibir o percentual real e o tempo decorrido, com uma seleção pendente manual. Testes em test_ampliar.py e test_calibracao.py. Em telas estreitas, uma regra de grade em fila.css quebrava a linha em duas. A linha de arquivo agora mantém os três campos juntos. O registro de desinstalação não basta para identificar qual programa o menu abre. Conferir também o comando efetivo da associação de cada extensão.

Em 16/12/2026, a versão 1.0.2 substituiu a demonstração de nitidez por três tamanhos de uma arte nítida. A entrada de 1080 × 960 veio de docs/tucano.svg renderizado no Edge. As duas saídas vieram da CLI compilada em Rápido. Ver resultados em VALIDACAO.md.

O instalador mantém o destino anterior para evitar uma segunda instalação conflitante. Os nomes visíveis, atalhos e créditos foram corrigidos. Quem usa uma versão anterior precisa desinstalá-la antes de instalar outra no mesmo destino.

A pasta tools/fila-prompts mantém os nomes técnicos existentes. A identidade de tela é Tucano. A automação continua usando UpscaleCLI.exe. Os dados de desenvolvimento e da versão instalada são independentes. Não carregar nenhum banco do diretório onde o programa está instalado.

A falta do diretório win-arm64 do WebView2Loader impedia até uma abertura em x64, porque o pywebview confere três arquiteturas. Manter os três diretórios. Uma compilação antiga também misturou versões de módulos. Usar uma pasta nova e manter a verificação do contrato no arquivo upscale.spec.

O botão do alfinete controla o espaço de 8 px à esquerda. Uma regra que zerava a margem direita do balão havia juntado os botões em telas estreitas. Em escalas fracionárias do Windows, a medida geométrica pode diferir por centésimos de pixel do valor CSS. Testar os dois controles ligados.

## 17/12/2026 · Fila da versão aberta

O menu legado desapareceu a partir de 101 itens. A fila interna aceitou 183. O receptor por usuário funcionou ativo nesta sessão, mas houve erro de classe não registrada na ativação a frio. Menu-Tucano.cmd reativa a sessão manualmente. A retomada guarda o estado na janela atual. Uma janela já em execução precisa ser reaberta para carregar código novo.

## 17/12/2026 · Repetição intencional

Índice persistente apenas das ampliações gravadas pela nova janela. Uma imagem reexportada com outros bytes pode deixar de ser reconhecida. Para ampliar mais, selecionar a saída anterior. As cópias antigas com nome e dimensões compatíveis recebem alerta sem garantia de identidade. Nenhuma migração ou remoção dos arquivos do usuário.

## 17/12/2026 · Limpeza da fila e modo leve

Limpar afeta somente a fila de imagens em memória. Tentar em modo leve substitui o rótulo anterior da tentativa com blocos de 32 px.

## 17/12/2026 · Temas e seleção

Tema claro na versão aberta com persistência por usuário. O seletor inicial mantém Selecionar imagens. Com itens selecionados aparece Trocar, com descrição Trocar imagens.


## 1.0.6 · 17/12/2026

O Windows não ativou o receptor sob demanda neste computador. O instalador usa --pasta para lotes completos. Confirmada a abertura de 183 JPGs pelo executável sem serviço de login. Para subconjuntos grandes, arrastar a seleção.


## 1.0.7 · 17/12/2026

A instalação encontrada era 1.0.4, anterior ao aviso. A atualização local para 1.0.7 manteve menu e atalho. O ambiente com dados também no cache local do Codex deixou parte do perfil na origem. Foi necessário mover separadamente a fila e as calibrações restantes. Não presumir que uma pasta visível contém todo o perfil.


## 1.0.8 · 17/12/2026

O receptor experimental estava ativo e o verbo instalado ficou sem command após a atualização. Receptor removido localmente e registro da instalação restaurado. Não reativar o receptor no computador com Tucano instalado. Para seleções acima do limite do Windows, usar arraste ou comando da pasta.

17/12/2026 — Correção local do menu 1.0.8. O Explorer via o registro da 1.0.4 e apontava para uma pasta ausente, embora a consulta no Codex mostrasse 1.0.8. Registros do aplicativo e comandos corrigidos na sessão do Explorer. IContextMenu acionado por processo iniciado pelo Explorer em desktop isolado abriu fila com 14 JPGs reais sem ampliar. Conferir sempre a versão pelo Explorer. Menu moderno e seleção de 183 não alterados.


17/12/2026 — Edição 1.0.8 do comunicado em Comunicado-Tucano-1.0.8. Editavel/notas.html usa os recursos relativos e impressão em 540 × 675 CSS px. Exportar cada article com escala 2 para WhatsApp. A edição anterior descrevia uma versão em teste.

17/12/2026 — Tucano Flash é o nome local do atalho direto. Registro do Explorer conferido nas quatro extensões e verbos Tucano Flash e Tucano observados em um JPG. Fonte do instalador ajustada sem recompilar. Menu moderno pendente.

17/12/2026 — Compilação local 1.0.9 com Tucano Flash. 74 testes de código e prova NSIS isolada passaram. Aplicativo/Tucano.exe gerou cópias 3× de JPG, JPEG, PNG e WebP sem janela, preservando originais. Instalador local conferido por SHA-256. Sem instalação real ou publicação desta versão. Menu moderno segue pendente.
