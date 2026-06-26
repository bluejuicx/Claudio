import discord
from discord import app_commands
import os
import asyncio

# ==================== CONFIGURACIÓN ====================
intents = discord.Intents.default()
intents.message_content = False  # No lo necesitas con slash commands

class MyBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        print("Setup hook ejecutado - Comandos cargados")

bot = MyBot()


# ==================== EVENTOS ====================
@bot.event
async def on_ready():
    print(f'✅ Bot conectado como {bot.user} (ID: {bot.user.id})')
    # No hagas tree.sync() aquí en producción


# ==================== COMANDO SYNC ====================
@bot.tree.command(name="sync", description="Sincroniza los comandos slash (Solo owner)")
@app_commands.describe(guild_id="ID del servidor para sincronizar (opcional)")
async def sync(interaction: discord.Interaction, guild_id: str = None):
    if interaction.user.id != 1519116734697705574:  # ← Cambia esto por TU ID de Discord
        await interaction.response.send_message("❌ No tienes permiso para usar este comando.", ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    try:
        if guild_id:
            guild = discord.Object(id=int(guild_id))
            await bot.tree.sync(guild=guild)
            await interaction.followup.send(f"✅ Comandos sincronizados **localmente** en el servidor `{guild_id}`", ephemeral=True)
        else:
            await bot.tree.sync()
            await interaction.followup.send("✅ Comandos sincronizados **globalmente**.\n⚠️ Puede tardar hasta 1 hora en aparecer.", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"❌ Error al sincronizar: {e}", ephemeral=True)


# ==================== VIEW PARA CUSTOMMESSAGE ====================
class CustomMessageView(discord.ui.View):
    def __init__(self, mensaje: str, veces: int, interaction: discord.Interaction):
        super().__init__(timeout=120)
        self.mensaje = mensaje
        self.veces = veces
        self.original_interaction = interaction

    @discord.ui.button(label="✅ Publicar", style=discord.ButtonStyle.success)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=True)

        # Desactivar botones
        for child in self.children:
            child.disabled = True
        await self.original_interaction.edit_original_response(view=self)

        channel = interaction.channel
        enviados = 0

        for i in range(self.veces):
            try:
                await channel.send(self.mensaje)
                enviados += 1
                await asyncio.sleep(1.2)  # Evita rate limits
            except Exception as e:
                await interaction.followup.send(f"⚠️ Error en el mensaje {i+1}: {e}", ephemeral=True)
                break

        await interaction.followup.send(f"✅ **Listo!** Se enviaron **{enviados}** mensajes.", ephemeral=True)

    @discord.ui.button(label="❌ Cancelar", style=discord.ButtonStyle.danger)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        for child in self.children:
            child.disabled = True
        await self.original_interaction.edit_original_response(view=self)
        await interaction.response.send_message("❌ Operación cancelada.", ephemeral=True)


# ==================== COMANDO CUSTOMMESSAGE ====================
@bot.tree.command(name="custommessage", description="Envía un mensaje personalizado varias veces")
@app_commands.describe(
    mensaje="Texto del mensaje a enviar",
    veces="Cuántas veces repetirlo (máximo 20)"
)
@app_commands.default_permissions(manage_messages=True)   # Solo usuarios con permiso de gestionar mensajes
@app_commands.checks.cooldown(1, 45.0, key=lambda i: i.user.id)
async def custommessage(interaction: discord.Interaction, mensaje: str, veces: int):
    if veces < 1 or veces > 20:
        await interaction.response.send_message("❌ Las repeticiones deben estar entre **1 y 20**.", ephemeral=True)
        return

    if len(mensaje) > 1900:
        await interaction.response.send_message("❌ El mensaje es demasiado largo.", ephemeral=True)
        return

    embed = discord.Embed(
        title="¿Publicar este mensaje?",
        description=f"**Mensaje:**\n{mensaje}\n\n**Repeticiones:** `{veces}`",
        color=discord.Color.blurple()
    )

    view = CustomMessageView(mensaje, veces, interaction)
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


# ==================== EJECUCIÓN ====================
if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        print("❌ No se encontró la variable DISCORD_TOKEN")
    else:
        bot.run(token)
