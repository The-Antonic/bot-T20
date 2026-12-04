# Loja de Nimb — Bot de loja para Discord

Bot independente para administrar uma loja de itens de Tormenta 20 dentro do Discord. Não depende de integração com o Fichas de Nimb.

## Comandos dos jogadores

| Comando | O que faz |
|---|---|
| `/carteira` e `/saldo` | Mostram o saldo pessoal. |
| `/itens` | Lista os itens disponíveis. |
| `/item` | Consulta detalhes de um item pelo ID. |
| `/comprar` | Monta a compra; o dinheiro só é descontado após clicar em Confirmar. Em seguida, recebe um comprovante privado. |
| `/extrato` | Mostra as movimentações da carteira. |
| `/historico` | Mostra as compras recentes. |

## Comandos de administração

| Comando | O que faz |
|---|---|
| `/adicionar_item` | Cadastra item, preço, descrição e estoque. |
| `/remover_item` | Desativa um item do catálogo sem apagar compras antigas. |
| `/ajustar_saldo` | Adiciona ou retira dinheiro de um jogador. |
| `/estornar` | Devolve uma compra uma única vez e registra o estorno. |

Os comandos administrativos exigem a permissão **Administrador** no servidor.

## Regras importantes

- Valores são guardados em centavos para evitar erros de arredondamento.
- A compra valida saldo e estoque e registra o pedido em uma transação única.
- Estoque `-1` significa ilimitado.
- O bot impede saldo negativo e estorno duplicado.
- O comprovante informa o número do pedido, item, quantidade, total e saldo restante.

## Configuração

1. Instale Python 3.11 ou superior.
2. Instale as bibliotecas: `pip install -r requirements.txt`.
3. Copie `.env.example` para um arquivo chamado `.env`.
4. Coloque o token do bot na variável `DISCORD_TOKEN`.
5. Execute: `python bot.py`.

**Nunca coloque o token real no GitHub.** O arquivo `.env` já está protegido pelo `.gitignore`.

## Próxima etapa

Conectar o bot a um servidor de teste do Discord, validar os comandos e depois configurar hospedagem contínua. O GitHub guarda o código, mas não mantém o bot ligado 24 horas sozinho.
