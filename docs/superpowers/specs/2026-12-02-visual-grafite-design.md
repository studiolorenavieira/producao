# Visual novo "Grafite" — Gestão de Produção

*02/12/2026 · aprovado por Marcelo ("gostei, pode aplicar")*

## Por quê
O sistema tem "cara de IA": 36 emojis nos títulos, etiquetas em 6 cores sem regra, títulos em negrito pesado (800), cabeçalhos em MAIÚSCULAS, fonte Inter padrão. Marcelo quer um visual sóbrio e próprio, antes de criar as abas novas (Pilotos, Consertos), que já nascem nesse visual.

## Objetivo
- Trocar só a aparência do sistema inteiro para a direção **B · Grafite** (protótipo: https://claude.ai/artifact/5xmydEMowDSU14jPZ7HLrL).
- Nada muda no funcionamento: mesmas abas, botões, cálculos, banco.

## Não é objetivo
- Criar as abas Pilotos e Consertos (próximos passos, com design próprio).
- Mexer em segurança do banco (passo 4).

## Anti-objetivo
- Quebrar qualquer tela que a Thannara e a Luciene usam hoje.

## Decisões (do Marcelo)
- Escuro, sóbrio, amarelo só no que importa.
- Menu na lateral, agrupado em "Produção" e "Gestão", **recolhível** para uma faixa de ícones, para não roubar largura.
- Referência do modelo e nome com destaque sutil (etiqueta amarela suave + nome em branco).
- Conteúdo se ajusta à largura; nada de rolar para o lado para ver colunas do quadro.

## Abordagens consideradas
- A · Ateliê (claro, editorial) — não escolhida.
- **B · Grafite (escuro, menu lateral recolhível) — escolhida.**
- C · Ficha técnica (claro, lista com linha do tempo) — o formato "linha do tempo" pode voltar como visão da aba Pilotos.

## Como (decisões do construtor, marcadas como minhas)
- Fontes Geist + Geist Mono; paleta grafite (#111113 / #18181B / #1F1F23, bordas brancas a 7%), textos #EDEDEF / #A1A1AA / #8B8B94; acento #D4B24C.
- Botão principal em branco-gelo com texto escuro.
- Emojis trocados por ícones de traço (ou removidos quando só decoram).
- Etiquetas de status: tons rebaixados, mesma forma.
- Menu lembra aberto/recolhido por pessoa (localStorage). No celular, o menu vira barra de abas rolável como hoje.
- **Entrega segura:** a versão nova sobe primeiro em `/producao/novo/` usando os dados reais. Marcelo e Thannara testam; só depois ela substitui a página principal.
