import os
from decimal import Decimal, InvalidOperation

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

import database

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")


def money(cents: int) -> str:
    whole, rest = divmod(abs(cents), 100)
    formatted = f"{whole:,}".replace(",", ".")
    return f"{'-' if cents < 0 else ''}{formatted},{rest:02d} T$"


def parse_money(value: str) -> int:
    cleaned = value.strip().lower().replace("t$", "").replace(" ", "")
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            cleaned = cleaned.replace(",", "")
    else:
        cleaned = cleaned.replace(",", ".")
    try:
        amount = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError("Valor inválido. Exemplo: 150 ou 25,50.") from exc
    if not amount.is_finite() or amount < 0 or amount != amount.quantize(Decimal("0.01")):
        raise ValueError("Use um valor positivo com até duas casas decimais.")
    return int(amount * 100)


async def item_autocomplete(interaction: discord.Interaction, current: str):
    rows = await database.search_items(current)
    return [app_commands.Choice(name=f"{r[1]} — {money(r[2])}", value=r[0]) for r in rows[:25]]


class LojaDeNimb(commands.Bot):
    async def setup_hook(self):
        await database.initialize_database()
        await self.tree.sync()


bot = LojaDeNimb(command_prefix="!", intents=discord.Intents.default())


def build_store_embed(rows):
    embed = discord.Embed(
        title="✨ Loja de Nimb",
        description="**O mercado de Arton está aberto!**\nConsulte os produtos e preços abaixo. Para comprar, use /comprar.",
        color=discord.Color.from_rgb(126, 82, 190),
    )
    if not rows:
        embed.description += "\n\n_O catálogo ainda está vazio._"
    else:
        lines = []
        for item_id, name, price, description, stock in rows[:35]:
            stock_text = "Ilimitado" if stock == -1 else f"{stock} disponível(is)"
            line = f"**#{item_id} · {name}** — {money(price)}\n{(description or 'Sem descrição.')[:100]} · Estoque: {stock_text}"
            if sum(len(x) for x in lines) + len(line) > 3800:
                lines.append("_Há mais itens. Use /itens para ver o catálogo completo._")
                break
            lines.append(line)
        embed.description += "\n\n" + "\n\n".join(lines)
    embed.set_footer(text="Loja de Nimb · Valores em Tibares (T$)")
    return embed


async def refresh_store_panel(guild):
    channel_id, message_id, _ = await database.get_guild_settings(guild.id)
    if not channel_id or not message_id:
        return
    channel = guild.get_channel(channel_id)
    if channel is None:
        try:
            channel = await bot.fetch_channel(channel_id)
        except discord.HTTPException:
            return
    try:
        message = await channel.fetch_message(message_id)
        await message.edit(embed=build_store_embed(await database.list_items(100, 0)))
    except discord.HTTPException:
        return


async def publish_purchase_receipt(interaction, result):
    if interaction.guild is None:
        return None
    _, _, forum_id = await database.get_guild_settings(interaction.guild.id)
    if not forum_id:
        return None
    forum = interaction.guild.get_channel(forum_id)
    if forum is None:
        try:
            forum = await bot.fetch_channel(forum_id)
        except discord.HTTPException:
            return None
    if not isinstance(forum, discord.ForumChannel):
        return None

    thread_id = await database.get_purchase_thread(interaction.guild.id, interaction.user.id)
    thread = interaction.guild.get_thread(thread_id) if thread_id else None
    if thread is None and thread_id:
        try:
            fetched = await bot.fetch_channel(thread_id)
            if isinstance(fetched, discord.Thread):
                thread = fetched
        except discord.HTTPException:
            thread = None
    if thread is None:
        created = await forum.create_thread(
            name=f"Compras · {interaction.user.display_name}"[:100],
            content=f"🧾 **Histórico de compras de {interaction.user.mention}**\nConta vinculada pelo ID Discord: {interaction.user.id}",
            reason="Registro automático da primeira compra do jogador",
        )
        thread = created.thread
        await database.save_purchase_thread(interaction.guild.id, interaction.user.id, thread.id)
    elif thread.archived:
        try:
            await thread.edit(archived=False)
        except discord.HTTPException:
            return None

    invoice = discord.Embed(title=f"🧾 Nota de compra #{result['order_id']}",
        color=discord.Color.green(), timestamp=discord.utils.utcnow())
    invoice.add_field(name="Comprador", value=f"{interaction.user.mention} · ID {interaction.user.id}", inline=False)
    invoice.add_field(name="Produto", value=result["name"], inline=True)
    invoice.add_field(name="Quantidade", value=str(result["quantity"]), inline=True)
    invoice.add_field(name="Preço unitário", value=money(result["unit_price"]), inline=True)
    invoice.add_field(name="Total pago", value=f"**{money(result['total'])}**", inline=True)
    invoice.add_field(name="Saldo restante", value=money(result["balance"]), inline=True)
    invoice.set_footer(text="Loja de Nimb · Registro automático")
    await thread.send(embed=invoice)
    return thread


@bot.event
async def on_ready():
    print(f"Loja de Nimb conectada como {bot.user}.")


@bot.tree.command(name="carteira", description="Mostra seu saldo atual.")
async def carteira(interaction: discord.Interaction):
    balance = await database.get_balance(interaction.user.id)
    await interaction.response.send_message(f"💰 **Sua carteira**\nSaldo disponível: **{money(balance)}**", ephemeral=True)


@bot.tree.command(name="saldo", description="Consulta seu saldo em T$." )
async def saldo(interaction: discord.Interaction):
    balance = await database.get_balance(interaction.user.id)
    await interaction.response.send_message(
        f"💰 Seu saldo atual é **{money(balance)}**.",
        ephemeral=True,
    )


@bot.tree.command(name="itens", description="Mostra os itens disponíveis na loja.")
@app_commands.describe(pagina="Página do catálogo")
async def itens(interaction: discord.Interaction, pagina: app_commands.Range[int, 1, 100] = 1):
    rows = await database.list_items(10, (pagina - 1) * 10)
    if not rows:
        await interaction.response.send_message("Não há itens nesta página.", ephemeral=True)
        return
    embed = discord.Embed(title="🏪 Loja de Nimb — Catálogo", color=discord.Color.gold())
    for item_id, name, price, description, stock in rows:
        stock_label = "Ilimitado" if stock == -1 else str(stock)
        embed.add_field(name=f"#{item_id} · {name} — {money(price)}",
                        value=f"{(description or 'Sem descrição.')[:180]}\nEstoque: {stock_label}", inline=False)
    embed.set_footer(text=f"Página {pagina} · Use /comprar para adquirir.")
    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name="item", description="Consulta um item pelo ID.")
async def item(interaction: discord.Interaction, item_id: app_commands.Range[int, 1, 2147483647]):
    row = await database.get_item(item_id)
    if not row:
        await interaction.response.send_message("Item não encontrado.", ephemeral=True)
        return
    _, name, price, description, stock = row
    embed = discord.Embed(title=name, description=description or "Sem descrição.", color=discord.Color.gold())
    embed.add_field(name="Preço", value=money(price))
    embed.add_field(name="Estoque", value="Ilimitado" if stock == -1 else str(stock))
    await interaction.response.send_message(embed=embed, ephemeral=True)


class PurchaseConfirmView(discord.ui.View):
    def __init__(self, user_id: int, item_id: int, quantity: int):
        super().__init__(timeout=60)
        self.user_id = user_id
        self.item_id = item_id
        self.quantity = quantity

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Esse carrinho pertence a outra pessoa.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Confirmar compra", style=discord.ButtonStyle.success, emoji="🛒")
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        try:
            result = await database.purchase(self.user_id, self.item_id, self.quantity)
        except ValueError as exc:
            for child in self.children:
                child.disabled = True
            await interaction.edit_original_response(content=f"❌ Compra não realizada: {exc}", embed=None, view=None)
            return

        embed = discord.Embed(
            title=f"🧾 Comprovante da compra #{result['order_id']}",
            color=discord.Color.green(),
        )
        embed.add_field(name="Item", value=result["name"], inline=True)
        embed.add_field(name="Quantidade", value=str(result["quantity"]), inline=True)
        embed.add_field(name="Preço unitário", value=money(result["unit_price"]), inline=True)
        embed.add_field(name="Total pago", value=f"**{money(result['total'])}**", inline=True)
        embed.add_field(name="Saldo restante", value=money(result["balance"]), inline=True)
        embed.set_footer(text="Loja de Nimb · Compra registrada no seu histórico.")
        receipt_thread = None
        try:
            receipt_thread = await publish_purchase_receipt(interaction, result)
        except discord.HTTPException:
            receipt_thread = None
        if receipt_thread:
            embed.add_field(name="Registro da loja", value=f"Nota salva em {receipt_thread.mention}.", inline=False)
        for child in self.children:
            child.disabled = True
        await interaction.edit_original_response(content=None, embed=embed, view=None)
        if interaction.guild:
            await refresh_store_panel(interaction.guild)

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary, emoji="✖️")
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content="Compra cancelada. Nenhum valor foi descontado.", embed=None, view=None)


@bot.tree.command(name="comprar", description="Monta e confirma a compra de um item.")
@app_commands.autocomplete(item_id=item_autocomplete)
@app_commands.describe(item_id="Pesquise e selecione o item", quantidade="Quantidade (máximo 99)")
async def comprar(
    interaction: discord.Interaction,
    item_id: int,
    quantidade: app_commands.Range[int, 1, 99] = 1,
):
    row = await database.get_item(item_id)
    if not row:
        await interaction.response.send_message("Item não encontrado ou indisponível.", ephemeral=True)
        return
    _, name, price, description, stock = row
    total = price * quantidade
    balance = await database.get_balance(interaction.user.id)
    if stock != -1 and stock < quantidade:
        await interaction.response.send_message(f"Estoque insuficiente. Disponível: {stock}.", ephemeral=True)
        return
    if balance < total:
        await interaction.response.send_message(
            f"Saldo insuficiente. A compra custa {money(total)} e sua carteira tem {money(balance)}.",
            ephemeral=True,
        )
        return

    embed = discord.Embed(title="🛒 Confirme sua compra", color=discord.Color.gold())
    embed.add_field(name="Item", value=name, inline=True)
    embed.add_field(name="Quantidade", value=str(quantidade), inline=True)
    embed.add_field(name="Preço unitário", value=money(price), inline=True)
    embed.add_field(name="Total", value=f"**{money(total)}**", inline=True)
    embed.add_field(name="Saldo após a compra", value=money(balance - total), inline=True)
    embed.set_footer(text="O dinheiro só será descontado quando você clicar em Confirmar compra.")
    await interaction.response.send_message(
        embed=embed,
        view=PurchaseConfirmView(interaction.user.id, item_id, quantidade),
        ephemeral=True,
    )


@bot.tree.command(name="extrato", description="Mostra suas últimas movimentações.")
async def extrato(interaction: discord.Interaction):
    rows = await database.statement(interaction.user.id)
    if not rows:
        await interaction.response.send_message("Sua carteira ainda não tem movimentações.", ephemeral=True)
        return
    embed = discord.Embed(title="📜 Extrato da carteira", color=discord.Color.blurple())
    lines = []
    for amount, kind, description, created in rows:
        sign = "+" if amount > 0 else ""
        lines.append(f"**{sign}{money(amount)}** · {description}\n_{created}_")
    embed.description = "\n".join(lines)[:4000]
    embed.set_footer(text="Movimentações mais recentes primeiro.")
    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name="historico", description="Mostra suas compras recentes.")
async def historico(interaction: discord.Interaction):
    rows = await database.history(interaction.user.id)
    if not rows:
        await interaction.response.send_message("Você ainda não fez compras.", ephemeral=True)
        return
    embed = discord.Embed(title="🛍️ Histórico de compras", color=discord.Color.blurple())
    for order_id, total, status, created in rows:
        label = "Pago" if status == "paid" else "Estornado"
        embed.add_field(name=f"Compra #{order_id} · {money(total)}",
                        value=f"Status: {label} · {created}", inline=False)
    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name="configurar_loja", description="Publica o painel de produtos neste canal.")
@app_commands.checks.has_permissions(administrator=True)
async def configurar_loja(interaction: discord.Interaction, canal: discord.TextChannel):
    message = await canal.send(embed=build_store_embed(await database.list_items(100, 0)))
    await database.set_guild_setting(interaction.guild_id, store_channel_id=canal.id, store_message_id=message.id)
    await interaction.response.send_message(f"✅ Painel da loja publicado em {canal.mention}.", ephemeral=True)


@bot.tree.command(name="configurar_compras", description="Define o canal de fórum das notas de compra.")
@app_commands.checks.has_permissions(administrator=True)
async def configurar_compras(interaction: discord.Interaction, canal: discord.ForumChannel):
    await database.set_guild_setting(interaction.guild_id, purchase_forum_id=canal.id)
    await interaction.response.send_message(
        f"✅ Fórum configurado: {canal.mention}. Cada comprador terá um tópico próprio com suas notas.",
        ephemeral=True,
    )


@bot.tree.command(name="adicionar_item", description="Cadastra um item (administradores).")
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(nome="Nome", preco="Preço em T$, exemplo 150 ou 25,50",
                       descricao="Descrição do item", estoque="Quantidade; -1 significa ilimitado")
async def adicionar_item(interaction: discord.Interaction, nome: str, preco: str,
                         descricao: str = "", estoque: int = -1):
    if len(nome) > 100 or len(descricao) > 500 or not -1 <= estoque <= 100000:
        await interaction.response.send_message("Nome, descrição ou estoque fora do limite.", ephemeral=True)
        return
    try:
        price = parse_money(preco)
        item_id = await database.add_item(nome, price, descricao, estoque)
    except ValueError as exc:
        await interaction.response.send_message(f"❌ {exc}", ephemeral=True)
        return
    except Exception:
        await interaction.response.send_message("Não foi possível cadastrar. Verifique se já existe item com esse nome.", ephemeral=True)
        return
    await interaction.response.send_message(f"✅ {nome} cadastrado como item número {item_id} por {money(price)}.", ephemeral=True)
    if interaction.guild:
        await refresh_store_panel(interaction.guild)


@bot.tree.command(name="remover_item", description="Remove um item do catálogo (administradores).")
@app_commands.checks.has_permissions(administrator=True)
async def remover_item(interaction: discord.Interaction, item_id: app_commands.Range[int, 1, 2147483647]):
    removed = await database.deactivate_item(item_id)
    await interaction.response.send_message("✅ Item removido do catálogo." if removed else "Item não encontrado ou já removido.", ephemeral=True)
    if removed and interaction.guild:
        await refresh_store_panel(interaction.guild)


@bot.tree.command(name="ajustar_saldo", description="Adiciona ou retira dinheiro (administradores).")
@app_commands.checks.has_permissions(administrator=True)
@app_commands.choices(operacao=[
    app_commands.Choice(name="Adicionar", value="adicionar"),
    app_commands.Choice(name="Retirar", value="retirar"),
])
@app_commands.describe(jogador="Jogador", operacao="Tipo de ajuste", valor="Valor em T$, exemplo 100 ou 25,50")
async def ajustar_saldo(interaction: discord.Interaction, jogador: discord.Member,
                        operacao: app_commands.Choice[str], valor: str):
    try:
        cents = parse_money(valor)
        if cents == 0:
            raise ValueError("O valor precisa ser maior que zero.")
        if operacao.value == "retirar":
            cents = -cents
        balance = await database.adjust_balance(jogador.id, cents,
                    f"Ajuste por {interaction.user} ({interaction.user.id})")
    except ValueError as exc:
        await interaction.response.send_message(f"❌ {exc}", ephemeral=True)
        return
    await interaction.response.send_message(f"✅ Carteira de {jogador.mention} atualizada. Saldo: **{money(balance)}**.", ephemeral=True)


@bot.tree.command(name="estornar", description="Devolve o valor de uma compra (administradores).")
@app_commands.checks.has_permissions(administrator=True)
async def estornar(interaction: discord.Interaction, compra_id: app_commands.Range[int, 1, 2147483647]):
    try:
        user_id, total = await database.refund(compra_id, interaction.user.id)
    except ValueError as exc:
        await interaction.response.send_message(f"❌ {exc}", ephemeral=True)
        return
    await interaction.response.send_message(f"✅ Compra #{compra_id} estornada. {money(total)} devolvidos à carteira de <@{user_id}>.", ephemeral=True)


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    if isinstance(error, app_commands.MissingPermissions):
        message = "⛔ Esse comando é exclusivo para administradores."
    else:
        message = "Ocorreu um erro ao executar o comando. Tente novamente."
    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


@bot.tree.command(name="importar_catalogo", description="Importa os itens gerais do catálogo inicial (administradores).")
@app_commands.checks.has_permissions(administrator=True)
async def importar_catalogo(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    try:
        added, skipped = await database.import_catalog_seed()
    except (OSError, ValueError, KeyError) as exc:
        await interaction.followup.send(f"❌ Não foi possível importar o catálogo: {exc}", ephemeral=True)
        return
    await interaction.followup.send(
        f"✅ Importação concluída! **{added}** itens novos adicionados; **{skipped}** já existiam e foram ignorados. "
        "O item com preço variável foi mantido desativado para evitar cobrança incorreta.",
        ephemeral=True,
    )
    if interaction.guild:
        await refresh_store_panel(interaction.guild)


@bot.tree.command(name="definir_preco_item", description="Define o preço e ativa um item pendente (administradores).")
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(item_id="ID do item no catálogo", preco="Novo preço em T$, exemplo 150 ou 25,50")
async def definir_preco_item(interaction: discord.Interaction, item_id: app_commands.Range[int, 1, 2147483647], preco: str):
    try:
        price = parse_money(preco)
        updated = await database.set_item_price(item_id, price)
    except ValueError as exc:
        await interaction.response.send_message(f"❌ {exc}", ephemeral=True)
        return
    if not updated:
        await interaction.response.send_message("Item não encontrado.", ephemeral=True)
        return
    await interaction.response.send_message(
        f"✅ Preço atualizado para **{money(price)}** e item ativado.",
        ephemeral=True,
    )
    if interaction.guild:
        await refresh_store_panel(interaction.guild)


if __name__ == "__main__":
    if not TOKEN or TOKEN == "COLOQUE_SEU_TOKEN_AQUI":
        raise RuntimeError("Token não configurado. Configure DISCORD_TOKEN no arquivo .env.")
    bot.run(TOKEN)
