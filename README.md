# Loja de Nimb — Bot de loja para Discord

Bot independente para administrar uma loja de itens de Tormenta 20 dentro do Discord. Não depende de integração com o Fichas de Nimb.

## Configuração inicial (administradores)

| Comando | O que faz |
|---|---|
| /configurar_loja | Publica o painel visual com produtos e preços em um canal de texto. |
| /configurar_compras | Define um canal do tipo Fórum para guardar as notas de compra. |

Cada jogador terá um tópico próprio no fórum. Cada compra gera uma nota com o usuário do Discord, ID da conta, produto, quantidade, preço, total, saldo e data. A identificação usa o ID numérico imutável do Discord, não o apelido.

## Comandos dos jogadores

| Comando | O que faz |
|---|---|
| /carteira e /saldo | Mostram o saldo pessoal. |
| /itens | Lista os itens disponíveis. |
| /item | Consulta detalhes de um item pelo ID. |
| /comprar | Compra após confirmação; gera comprovante privado e registra a nota no tópico do comprador, se o fórum estiver configurado. |
| /extrato | Mostra as movimentações da carteira. |
| /historico | Mostra as compras recentes. |

## Comandos de administração

| Comando | O que faz |
|---|---|
| /adicionar_item | Cadastra item, preço, descrição e estoque. |
| /remover_item | Desativa um item sem apagar compras antigas. |
| /ajustar_saldo | Adiciona ou retira dinheiro de um jogador. |
| /estornar | Devolve uma compra uma única vez e registra o estorno. |

Os comandos administrativos exigem a permissão Administrador.

## Catálogo de Tormenta 20

O sistema aceita armas, armaduras, escudos, equipamentos, consumíveis, serviços e itens mágicos, com preço e estoque configuráveis. O banco começa vazio: os itens precisam ser cadastrados ou importados de uma lista que o administrador tenha direito de utilizar. O bot não presume preços oficiais nem inclui uma cópia integral do conteúdo dos livros.

## Regras e configuração técnica

- Valores são guardados em centavos para evitar erros de arredondamento.
- A compra valida saldo e estoque e registra o pedido em uma transação única.
- Estoque -1 significa ilimitado.
- O bot impede saldo negativo e estorno duplicado.
- O painel é atualizado quando itens são adicionados ou removidos.
- O bot precisa de permissões para enviar mensagens, incorporar links e criar/enviar mensagens em tópicos no Fórum escolhido.

1. Instale Python 3.11 ou superior.
2. Instale as bibliotecas: pip install -r requirements.txt.
3. Copie .env.example para um arquivo chamado .env.
4. Coloque o token na variável DISCORD_TOKEN.
5. Execute: python bot.py.

**Nunca coloque o token real no GitHub.** O arquivo .env já está protegido pelo .gitignore.

O GitHub guarda o código, mas não mantém o bot ligado 24 horas sozinho.