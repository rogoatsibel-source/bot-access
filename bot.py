import os
from threading import Thread
import discord
from discord.ext import commands
from flask import Flask

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix='!', intents=intents)

TARGET_ADMIN_ID = 1147472701410263041


# ================= WEB SERVER GIỮ BOT 24/24 CHO CRON-JOB =================
app = Flask('')


@app.route('/')
def home():
  return 'Bot dang chay!'


def run_web():
  port = int(os.environ.get('PORT', 8080))
  app.run(host='0.0.0.0', port=port)


def keep_alive():
  t = Thread(target=run_web, daemon=True)
  t.start()


# ================= BẢNG CHỌN MÀU VIỀN CHO !FAKE DẠNG KHUNG =================
class FakeColorSelect(discord.ui.Select):

  def __init__(self):
    options = [
        discord.SelectOption(
            label='Màu Vàng (Gold)',
            value='gold',
            emoji='🟡',
            description='Khung viền màu vàng',
        ),
        discord.SelectOption(
            label='Màu Xanh Dương (Blue)',
            value='blue',
            emoji='🔵',
            description='Khung viền màu xanh dương',
        ),
        discord.SelectOption(
            label='Màu Xanh Lá (Green)',
            value='green',
            emoji='🟢',
            description='Khung viền màu xanh lá',
        ),
        discord.SelectOption(
            label='Màu Đỏ (Red)',
            value='red',
            emoji='🔴',
            description='Khung viền màu đỏ',
        ),
        discord.SelectOption(
            label='Màu Tím (Purple)',
            value='purple',
            emoji='🟣',
            description='Khung viền màu tím',
        ),
    ]
    super().__init__(
        placeholder='🎨 Chọn màu viền khung tin nhắn...',
        min_values=1,
        max_values=1,
        options=options,
    )

  async def callback(self, interaction: discord.Interaction):
    color_map = {
        'gold': discord.Color.gold(),
        'blue': discord.Color.blue(),
        'green': discord.Color.green(),
        'red': discord.Color.red(),
        'purple': discord.Color.purple(),
    }
    selected_color = color_map.get(self.values[0], discord.Color.gold())

    await interaction.response.send_message(
        (
            '✍️ Nhắn nội dung (kèm ảnh nếu muốn) vào kênh này trong vòng 60'
            ' giây:'
        ),
        ephemeral=True,
    )

    def check(m):
      return (
          m.author.id == interaction.user.id
          and m.channel.id == interaction.channel.id
      )

    try:
      msg = await bot.wait_for('message', timeout=60.0, check=check)
      content_text = msg.content

      image_file = None
      if msg.attachments:
        image_file = await msg.attachments[0].to_file()

      try:
        await msg.delete()
      except Exception:
        pass

      embed = discord.Embed(
          description=content_text if content_text else None,
          color=selected_color,
      )

      if image_file:
        embed.set_image(url=f'attachment://{image_file.filename}')
        await interaction.channel.send(embed=embed, file=image_file)
      else:
        await interaction.channel.send(embed=embed)

    except Exception:
      try:
        await interaction.followup.send(
            '❌ Hết thời gian chờ hoặc có lỗi xảy ra!', ephemeral=True
        )
      except Exception:
        pass


class FakeColorView(discord.ui.View):

  def __init__(self):
    super().__init__(timeout=60)
    self.add_item(FakeColorSelect())


@bot.event
async def on_ready():
  print(f'🤖 Bot đã sẵn sàng với tên: {bot.user}')


# ================= LỆNH DUY NHẤT: !FAKE =================
@bot.command(name='fake')
async def fake_cmd(ctx, *, text: str = None):
  if ctx.author.id != TARGET_ADMIN_ID:
    return

  # Lưu lại file ảnh và tin nhắn đang được reply (nếu có) trước khi xóa lệnh
  image_file = None
  if ctx.message.attachments:
    try:
      image_file = await ctx.message.attachments[0].to_file()
    except Exception:
      pass

  replied_msg = None
  if ctx.message.reference and ctx.message.reference.message_id:
    try:
      replied_msg = await ctx.channel.fetch_message(
          ctx.message.reference.message_id
      )
    except Exception:
      pass

  try:
    await ctx.message.delete()
  except Exception:
    pass

  # Trường hợp 1: Gõ !fake kèm chữ hoặc đính kèm ảnh -> Bot nhắn lại y hệt
  if text or image_file:
    if replied_msg:
      await replied_msg.reply(content=text, file=image_file)
    else:
      await ctx.send(content=text, file=image_file)
    return

  # Trường hợp 2: Chỉ gõ !fake -> Mở bảng chọn màu viền Embed
  embed = discord.Embed(
      title='🎨 TẠO KHUNG TIN NHẮN FAKE',
      description='Chọn màu viền bên dưới để tạo khung tin nhắn (hỗ trợ ảnh):',
      color=discord.Color.gold(),
  )
  await ctx.send(embed=embed, view=FakeColorView(), delete_after=60)


keep_alive()
bot.run(
    'MTU0Mjc3NjcwOTMxNTY5MDUzNw.GCOIoS.420yMv5KGjz4zlN6gs3hxdDEc70qvk4_lmEzfQ'
)
