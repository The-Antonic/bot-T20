"""Ponto de entrada do bot Loja de Nimb."""

import os

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

import database

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")


def format_tibares(amount_cents: int) -> str:
    whole, cents = divmod(amount_cents, 100)
    formatted_whole = f"{whole:,}".replace(",", ".")
    return f"{formatted_whole},{cents:02d} T$"


class LojaDeNimb(commands.Bot):
    async def setup_hook(self) -> None:
        await database.initialize_database()
        await self.tree.sync()


bot = LojaDeNimb(
    command_prefix="!",
    intents=discord.Intents.default(),
)


@bot.event
async def on_ready() -> None:
    print(f"Loja de Nimb conectada como {bot.user}.")


@bot.tree.command(name="carteira", description="Mostra o saldo da sua carteira.")
async def carteira(interaction: discord.Interaction) -> None:
    balance = await database.get_balance(interaction.user.id)
    await interaction.response.send_message(
        f"💰 **Carteira de {interaction.user.display_name}**\n"
        f"Saldo disponível: **{format_tibares(balance)}**",
        ephemeral=True,
    )


@bot.tree.command(
    name="definir_saldo",
    description="Define o saldo de um jogador (somente administradores).",
)
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(
    jogador="Pessoa que receberá o saldo",
    tibares="Quantidade inteira de T$",
    centavos="Centavos adicionais (0 a 99)",
)
async def definir_saldo(
    interaction: discord.Interaction,
    jogador: discord.Member,
    tibares: app_commands.Range[int, 0, 100000000],
    centavos: app_commands.Range[int, 0, 99] = 0,
) -> None:
    total_cents = tibares * 100 + centavos
    await database.set_balance(
        jogador.id,
        total_cents,
        f"Saldo definido por {interaction.user} ({interaction.user.id})",
    )
    await interaction.response.send_message(
        f"✅ Carteira de {jogador.mention} atualizada para "
        f"**{format_tibares(total_cents)}**.",
        ephemeral=True,
    )


@definir_saldo.error
async def definir_saldo_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError,
) -> None:
    if isinstance(error, app_commands.MissingPermissions):
        message = "⛔ Apenas administradores podem usar esse comando."
    else:
        message = "Não consegui atualizar a carteira. Confira os valores e tente novamente."

    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(message, ephemeral=True)


if __name__ == "__main__":
    if not TOKEN or TOKEN == "COLOQUE_SEU_TOKEN_AQUI":
        raise RuntimeError(
            "Token não configurado. Copie .env.example para .env e preencha DISCORD_TOKEN."
        )
    bot.run(TOKEN)
