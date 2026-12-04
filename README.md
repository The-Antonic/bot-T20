# Loja de Nimb — Bot de Tormenta 20

Bot de Discord para administrar uma loja de itens de Tormenta 20.

## Funcionalidades planejadas

- Carteira individual de cada jogador.
- Catálogo de itens baseado nos dados públicos do Fichas de Nimb.
- Carrinho de compras com confirmação antes do pagamento.
- Desconto automático do saldo somente após confirmar a compra.
- Comprovante detalhado e histórico de compras.
- Comandos administrativos para ajustar carteiras e tratar compras.

## Situação do projeto

**Etapa 1 — Fundação:** configuração, banco SQLite e comandos básicos de carteira.

**Próximas etapas:** importar o catálogo, criar carrinho e checkout, gerar comprovantes, implementar histórico e finalizar os comandos administrativos.

## Fonte do catálogo

O projeto usa como referência o repositório público [YuriAlessandro/gerador-ficha-tormenta20](https://github.com/YuriAlessandro/gerador-ficha-tormenta20), publicado sob licença MIT. Os dados de equipamentos ficam no código público do frontend, incluindo arquivos como `src/data/systems/tormenta20/equipamentos.ts` e `equipamentos-gerais.ts`.

O repositório informa que o backend e recursos premium ficam em repositórios privados. Portanto, este bot não depende de uma API privada: a integração será feita a partir dos dados públicos permitidos, preservando os créditos e a licença aplicável.

## Como executar localmente

1. Instale Python 3.11 ou superior.
2. Instale as dependências com `pip install -r requirements.txt`.
3. Copie `.env.example` para `.env` e preencha o token do bot.
4. Execute `python bot.py`.

Nunca publique seu token do Discord. O arquivo `.env` não deve ser enviado ao GitHub.
