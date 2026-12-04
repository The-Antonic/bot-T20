# Loja de Nimb — Bot de Tormenta 20

Bot de Discord para administrar uma loja de itens de Tormenta 20.

## Funcionalidades planejadas

- Carteira individual de cada jogador.
- Catálogo de itens sincronizado com uma fonte permitida do Fichas de Nimb.
- Carrinho de compras com confirmação antes do pagamento.
- Desconto automático do saldo somente após confirmar a compra.
- Comprovante detalhado e histórico de compras.
- Comandos administrativos para ajustar carteiras e tratar compras.

## Situação do projeto

**Etapa 1 — Fundação:** estrutura inicial, configuração, banco SQLite e comandos básicos de carteira.

**Etapas seguintes:** integração do catálogo, carrinho, checkout, comprovantes, administração e hospedagem contínua.

## Como executar localmente

1. Instale Python 3.11 ou superior.
2. Instale as dependências com `pip install -r requirements.txt`.
3. Copie `.env.example` para `.env` e preencha o token do bot.
4. Execute `python bot.py`.

Nunca publique seu token do Discord. O arquivo `.env` não deve ser enviado ao GitHub.

## Observação sobre o catálogo

A integração com o Fichas de Nimb será implementada após confirmar uma fonte de dados pública e compatível com seus termos de uso. Até lá, o bot não presume a existência de uma API oficial.
