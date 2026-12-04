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
| /importar_catalogo | Importa os itens gerais do arquivo inicial, sem duplicar nomes. |\n| /definir_preco_item | Define o preço e ativa um item que foi importado sem preço fixo. |\n| /adicionar_item | Cadastra item, preço, descrição e estoque. |
| /remover_item | Desativa um item sem apagar compras antigas. |
| /ajustar_saldo | Adiciona ou retira dinheiro de um jogador. |
| /estornar | Devolve uma compra uma única vez e registra o estorno. |

Os comandos administrativos exigem a permissão Administrador.

## Catálogo inicial

O arquivo `catalogo_inicial.json` reúne 243 itens gerais transcritos das tabelas das páginas 32–34 do PDF enviado pelo administrador. A fonte é uma compilação não oficial, não um catálogo oficial ou completo de Tormenta 20. O arquivo guarda somente nomes, preços, categorias e observações de preço — não reproduz descrições ou regras dos livros.

Depois de iniciar o bot, um administrador pode executar `/importar_catalogo`. A importação é segura para repetir: itens com nomes já cadastrados são ignorados, sem sobrescrever preços ou estoques existentes. O item “Catalisador Concentrado” aparece desativado porque o PDF informa o preço como “3 x T$”, sem valor fixo. Serviços por quilômetro são identificados no nome do item.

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