# Tucano · Requisitos

Reconhecer JPEG, PNG e WebP pelo conteúdo. Mostrar a causa conhecida de falhas e oferecer relatório copiável. Consultar atualizações estáveis no GitHub ao abrir a janela, sem depender da internet para processar imagens.

Aceitar imagens soltas em toda a área interna livre da janela. Em repouso, substituir a seleção. Durante a ampliação, deixar o lote em andamento intacto e reservar a próxima seleção. Manter o botão de seleção acessível como alternativa e preservar a seleção ao rejeitar uma entrada inválida.

Durante um lote, mostrar a etapa, o tempo por imagem e o progresso comunicado pelo motor. Permitir escolher a próxima seleção sem interromper a atual. A seleção seguinte só começa por ação explícita. Nome, estado e tempo devem ocupar uma linha em qualquer largura suportada.

O programa amplia imagens locais para pessoas que trabalham com fotos e artes no Windows 10 ou 11 x64. A operação principal usa 2× ou 3× e dois modos. A primeira execução de cada modelo verifica a GPU. A escala pedida e a preservação dos originais em cópias são prioridades.

O editor de prompts e o histórico são opcionais por perfil. O botão de balão revela as abas. A integração com o Flow auxilia a colar, deixando o controle da geração com a pessoa. Um assistente local deve poder consultar o estado, acrescentar uma lista de prompts e ampliar em lote sem conduzir a janela.

A entrega é dupla. Um instalador por usuário atende a quem só quer usar o programa. O ZIP editável inclui os fontes e os testes. Ambos obtêm o motor oficial na preparação e conferem sua integridade. A página em docs reúne instruções e uma comparação real. O uso sem GPU Vulkan está fora do escopo.

O site deve apresentar a ampliação local no uso diário. Exibir a arte original e as versões 2× e 3× em tamanho proporcional. Explicar o uso básico em três passos, deixando os requisitos e a fila opcional nas dúvidas. Creditar Léo Novais uma vez no rodapé, com link para o perfil @euleonovais.

## 17/12/2026 · Fila da versão aberta

A versão aberta recebe uma seleção de mais de 100 imagens locais da mesma pasta. O usuário retoma uma fila interrompida ou repete um erro sem reprocessar os itens concluídos. A correção assistida mantém escala e modelo e respeita os limites de hardware.

## 17/12/2026 · Repetição intencional

Prevenir repetições acidentais na janela de ampliação sem impedir ampliar novamente. A confirmação de repetição sempre grava cópias. Usar a resolução intermediária no ajuste da carga, sem limite fixo de 3K na entrada.

## 17/12/2026 · Limpeza da fila e modo leve

Esvaziar a fila de imagens quando o processamento estiver parado. Apresentar a recuperação como tentativa, sem prometer sucesso.

## 17/12/2026 · Temas e seleção

Oferecer escolha persistente entre tema claro e escuro na versão aberta. O padrão inicial continua escuro.


## 1.0.6 · 17/12/2026

O menu opcional deve permitir carregar uma pasta local inteira mesmo quando o Windows oculta o comando de seleção múltipla.


## 1.0.7 · 17/12/2026

O usuário deve atualizar a instalação reconhecida sem desinstalar manualmente. Versões anteriores à 1.0.5 exigem baixar o instalador diretamente.


## 1.0.8 · 17/12/2026

Oferecer ampliação direta de uma única imagem local em 3× rápido com sufixo _3x, preservando original e cópias existentes. Manter WebP e o fluxo de fila.
