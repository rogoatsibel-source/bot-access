# ================= WATCHDOG CHỐNG TREO / MẤT KẾT NỐI GATEWAY =================
last_gateway_activity = time.time()
bot_ever_ready = False
WATCHDOG_TIMEOUT_SECONDS = 180


def touch_gateway_activity() -> None:
  global last_gateway_activity
  last_gateway_activity = time.time()


def _gateway_watchdog_loop() -> None:
  while True:
    time.sleep(30)
    if not bot_ever_ready:
      continue
    idle_time = time.time() - last_gateway_activity
    if bot.is_closed() or idle_time > WATCHDOG_TIMEOUT_SECONDS:
      print(
          "⚠️ [Watchdog] Phát hiện bot mất kết nối / treo quá"
          f" {int(idle_time)}s (closed={bot.is_closed()}), tự khởi động lại"
          " tiến trình..."
      )
      os._exit(1)


_watchdog_thread = Thread(target=_gateway_watchdog_loop, daemon=True)
_watchdog_thread.start()


@bot.event
async def on_connect():
  touch_gateway_activity()


@bot.event
async def on_resumed():
  touch_gateway_activity()


@bot.event
async def on_interaction(interaction: discord.Interaction):
  touch_gateway_activity()


# ================= LỆNH NHÁI LẠI TIN NHẮN & ẢNH (!ngu) =================
@bot.command(name="ngu")
async def ngu_cmd(ctx: commands.Context, *, mimic_text: str = ""):
  touch_gateway_activity()
  if not is_admin_user(ctx.author, ctx.guild):
    return

  files_to_send: list[discord.File] = []
  for att in ctx.message.attachments:
    files_to_send.append(
        discord.File(io.BytesIO(await att.read()), filename=att.filename)
    )

  if not mimic_text and not files_to_send:
    return

  try:
    await ctx.message.delete()
  except Exception:
    pass

  if files_to_send:
    await ctx.send(
        content=mimic_text if mimic_text else None,
        files=files_to_send,
        allowed_mentions=discord.AllowedMentions(users=True, roles=False),
    )
  else:
    await ctx.send(
        content=mimic_text,
        allowed_mentions=discord.AllowedMentions(users=True, roles=False),
    )


# ================= LỆNH ĐÁNH GIÁ PREMIUM (!rate) =================
@bot.command(name="rate")
async def rate_cmd(ctx: commands.Context):
  touch_gateway_activity()
  if not is_admin_user(ctx.author, ctx.guild):
    return
  try:
    await ctx.message.delete()
  except Exception:
    pass
  await ctx.send(RATING_PROMPT_TEXT, view=PremiumRatingView())


# ================= LỆNH TICKET MUA PREMIUM (!ticket, !ticketnote, !ticketsave) =================
@bot.command(name="ticket")
async def ticket_cmd(ctx: commands.Context):
  touch_gateway_activity()
  if not is_admin_user(ctx.author, ctx.guild):
    return
  embed = discord.Embed(
      description=PUBLIC_TICKET_PANEL_TEXT,
      color=discord.Color.blue(),
  )
  try:
    await ctx.message.delete()
  except Exception:
    pass
  await ctx.send(embed=embed, view=PersistentTicketPanelView())


@bot.command(name="ticketnote")
async def ticketnote_cmd(ctx: commands.Context, *, content_text: str = ""):
  touch_gateway_activity()
  if not isinstance(ctx.channel, discord.DMChannel):
    return
  if not is_admin_user(ctx.author):
    return

  cfg = load_ticket_config()
  cleaned = content_text.strip()

  qr_bytes: bytes | None = None
  for att in ctx.message.attachments:
    if any(
        att.filename.lower().endswith(ext)
        for ext in (".png", ".jpg", ".jpeg", ".webp")
    ):
      qr_bytes = await att.read()
      break

  if not cleaned and not qr_bytes:
    draft_ticket_notes[ctx.author.id] = {
        "note": cfg["note"],
        "qr_bytes": None,
        "qr_path": cfg.get("qr_path"),
    }
    await ctx.send(
        "📝 **Nội dung hướng dẫn mua Premium hiện tại** (gõ `!ticketnote"
        " <nội dung>` kèm ảnh QR hoặc gửi ảnh QR tiếp theo, sau đó gõ"
        " `!ticketsave` để lưu):\n"
        f"```text\n{cfg['note']}\n```"
    )
    return

  formatted = cleaned.replace("\\n", "\n") if cleaned else cfg["note"]
  draft_ticket_notes[ctx.author.id] = {
      "note": formatted,
      "qr_bytes": qr_bytes,
      "qr_path": cfg.get("qr_path") if not qr_bytes else None,
  }

  embed, qr_file = build_ticket_embed_with_qr(
      formatted,
      qr_path=cfg.get("qr_path") if not qr_bytes else None,
      qr_bytes=qr_bytes,
  )
  if qr_file:
    await ctx.send(
        "👀 **Bản nháp hướng dẫn mua Premium** — gõ `!ticketsave` để lưu chính"
        " thức:",
        embed=embed,
        file=qr_file,
    )
  else:
    await ctx.send(
        "👀 **Bản nháp hướng dẫn mua Premium** — gõ `!ticketsave` để lưu chính"
        " thức:",
        embed=embed,
    )


@bot.command(name="ticketsave")
async def ticketsave_cmd(ctx: commands.Context):
  touch_gateway_activity()
  if not isinstance(ctx.channel, discord.DMChannel):
    return
  if not is_admin_user(ctx.author):
    return
  draft = draft_ticket_notes.get(ctx.author.id)
  if not draft:
    await ctx.send(
        "⚠️ Chưa có bản nháp nào. Hãy dùng `!ticketnote <nội dung>` trước."
    )
    return

  qr_path = draft.get("qr_path")
  if draft.get("qr_bytes"):
    with open(TICKET_QR_FILE, "wb") as f:
      f.write(draft["qr_bytes"])
    qr_path = TICKET_QR_FILE

  save_ticket_config(draft["note"], qr_path)
  embed, qr_file = build_ticket_embed_with_qr(draft["note"], qr_path=qr_path)
  if qr_file:
    await ctx.send(
        "✅ **Đã lưu nội dung hướng dẫn mua Premium thành công!**",
        embed=embed,
        file=qr_file,
    )
  else:
    await ctx.send(
        "✅ **Đã lưu nội dung hướng dẫn mua Premium thành công!**",
        embed=embed,
    )


# ================= LỆNH !SUSPECT & !CHANGE =================
@bot.command(name="suspect")
async def suspect_cmd(ctx: commands.Context, target_id: str | None = None):
  touch_gateway_activity()
  if not is_admin_user(ctx.author, ctx.guild):
    return
  if not target_id or not target_id.strip().isdigit():
    await ctx.send("❌ Cú pháp: `!suspect [id user]`", delete_after=8)
    return
  uid_str = target_id.strip()
  suspect_data = load_json(SUSPECT_FILE)
  if suspect_data.get(uid_str):
    del suspect_data[uid_str]
    save_json(SUSPECT_FILE, suspect_data)
    await ctx.send(
        f"✅ Đã gỡ ID `{uid_str}` khỏi danh sách `!suspect`.", delete_after=8
    )
  else:
    suspect_data[uid_str] = True
    save_json(SUSPECT_FILE, suspect_data)
    await ctx.send(
        f"✅ Đã thêm ID `{uid_str}` vào danh sách `!suspect`.", delete_after=8
    )


@bot.command(name="change")
async def change_email_cmd(
    ctx: commands.Context,
    member: discord.Member | None = None,
    new_email: str | None = None,
):
  touch_gateway_activity()
  if not is_admin_user(ctx.author, ctx.guild):
    return
  email_pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
  if (
      not member
      or not new_email
      or not re.match(email_pattern, new_email.strip())
  ):
    await ctx.send("❌ Cú pháp: `!change @user newemail@domain.com`")
    return

  cleaned_mail = new_email.strip()
  user_data = load_user_emails()
  old_email = user_data.get(str(member.id), "None")
  user_data[str(member.id)] = cleaned_mail
  save_user_emails(user_data)

  msg = (
      "🔄 **EMAIL UPDATED**\n"
      f"> **👤 Member:** {member.mention}\n"
      f"> **📧 Previous:** `{old_email}`\n"
      f"> **📧 Current:** `{cleaned_mail}`"
  )
  await ctx.send(msg)


# ================= LỆNH !UPLOAD (LẦN 1: HỎI THÔNG TIN | LẦN 2: ĐĂNG KHUNG Ở KÊNH BẤT KỲ) =================
@bot.command(name="upload")
async def upload_cmd(ctx: commands.Context):
  touch_gateway_activity()
  if not can_upload_drive(ctx.author, ctx.guild):
    return

  staged = staged_uploads.get(ctx.author.id)

  if staged and staged.get("ready"):
    item_id = staged["item_id"]
    item_name = staged["item_name"]
    drive_link = staged["drive_link"]

    pending_data = load_json(PENDING_UPLOAD_FILE)
    pending_data[item_id] = {
        "item_name": item_name,
        "drive_link": drive_link,
    }
    save_json(PENDING_UPLOAD_FILE, pending_data)

    try:
      await ctx.message.delete()
    except Exception:
      pass

    msg_text = build_drive_request_message(staged)
    view = PersistentUploadView(item_id=item_id)
    sent_msg = await ctx.send(
        msg_text,
        view=view,
        allowed_mentions=discord.AllowedMentions(users=True),
    )

    map_data = load_json(MESSAGE_MAP_FILE)
    map_data[str(sent_msg.id)] = {
        "item_id": item_id,
        "item_name": item_name,
        "drive_link": drive_link,
    }
    save_json(MESSAGE_MAP_FILE, map_data)

    del staged_uploads[ctx.author.id]
    return

  def check_same_user_channel(m: discord.Message):
    return m.author.id == ctx.author.id and m.channel.id == ctx.channel.id

  try:
    await ctx.send(
        "1️⃣ Đây là **file** hay **folder**? Nhập `file` hoặc `folder`:"
    )
    m_type = await bot.wait_for(
        "message", timeout=180.0, check=check_same_user_channel
    )
    is_folder = m_type.content.strip().lower().startswith("folder")

    duration_str = None
    files_str = None

    if is_folder:
      await ctx.send("2️⃣ Nhập **số file** (ví dụ `24` hoặc `24 Files`):")
      m_metric = await bot.wait_for(
          "message", timeout=180.0, check=check_same_user_channel
      )
      raw_f = m_metric.content.strip()
      files_str = f"{raw_f} Files" if raw_f.isdigit() else raw_f
    else:
      await ctx.send("2️⃣ Nhập **Duration** (`MM:SS`, ví dụ `20:00`):")
      m_metric = await bot.wait_for(
          "message", timeout=180.0, check=check_same_user_channel
      )
      duration_str = m_metric.content.strip()

    await ctx.send("3️⃣ Nhập **Size** (ví dụ `6.7 GB`):")
    m_size = await bot.wait_for(
        "message", timeout=180.0, check=check_same_user_channel
    )
    size_str = m_size.content.strip()

    await ctx.send("4️⃣ Nhập **Link Google Drive**:")
    m_link = await bot.wait_for(
        "message", timeout=180.0, check=check_same_user_channel
    )
    raw_link = m_link.content.strip().strip("<>")
    item_id = extract_drive_id(raw_link)
    if not item_id:
      await ctx.send(
          "❌ Link Google Drive không hợp lệ. Vui lòng gõ `!upload` để làm lại."
      )
      return

    item_name, final_link = await asyncio.to_thread(
        fetch_drive_name_and_link, item_id, raw_link
    )

    staged_uploads[ctx.author.id] = {
        "ready": True,
        "uploader_id": ctx.author.id,
        "is_folder": is_folder,
        "item_id": item_id,
        "item_name": item_name,
        "drive_link": final_link,
        "duration_str": duration_str,
        "files_str": files_str,
        "size_str": size_str,
    }

    await ctx.send(
        "✅ Đã lưu thông tin! Bây giờ hãy vào kênh bất kỳ và gõ **`!upload`**"
        " thêm lần nữa để đăng khung duyệt link."
    )

  except asyncio.TimeoutError:
    await ctx.send(
        "⌛ Hết thời gian thao tác `!upload`. Vui lòng gõ `!upload` lại."
    )
  except Exception as e:
    await ctx.send(f"❌ Lỗi trong quá trình `!upload`: {e}")


# ================= LỆNH !TEASER & !TEASER2 =================
@bot.command(name="teaser")
async def teaser_cmd(ctx: commands.Context):
  touch_gateway_activity()
  await ctx.send(
      "📸 Vui lòng gửi từ **1 đến 10 tấm ảnh** cho bài Teaser (gửi xong, gõ"
      " **done** hoặc gửi văn bản luôn):"
  )
  image_bytes_list = []

  def check(m: discord.Message):
    return m.author == ctx.author and m.channel == ctx.channel

  try:
    content_text = None
    while len(image_bytes_list) < 10:
      msg = await bot.wait_for("message", timeout=120.0, check=check)
      if msg.content.lower() == "done":
        break
      for att in msg.attachments:
        if any(
            att.filename.lower().endswith(ext)
            for ext in [".png", ".jpg", ".jpeg", ".webp"]
        ):
          image_bytes_list.append(await att.read())
          if len(image_bytes_list) >= 10:
            break
      if (
          len(image_bytes_list) > 0
          and not msg.attachments
          and msg.content.lower() != "done"
      ):
        content_text = msg.content
        break

    if not image_bytes_list:
      await ctx.send("❌ Bạn chưa gửi tấm ảnh nào.")
      return

    if content_text is None:
      await ctx.send(
          "✍️ Đã nhận ảnh! Bây giờ hãy gửi **đoạn văn nội dung** bài viết"
          " teaser:"
      )
      text_msg = await bot.wait_for("message", timeout=120.0, check=check)
      content_text = text_msg.content

    save_json(
        PENDING_TEASER_FILE,
        {
            "content_text": content_text,
            "images": [list(b) for b in image_bytes_list[:10]],
        },
    )
    await ctx.send(
        "✅ Đã lưu thông tin Teaser! Bây giờ bạn hãy gõ lệnh `!teaser2` ở kênh"
        " muốn đăng bài."
    )
  except Exception as e:
    await ctx.send(f"❌ Đã xảy ra lỗi hoặc hết thời gian: {e}")


@bot.command(name="teaser2")
async def teaser2_cmd(ctx: commands.Context):
  touch_gateway_activity()
  data = load_json(PENDING_TEASER_FILE)
  if not data or "images" not in data:
    await ctx.send(
        "❌ Chưa có dữ liệu teaser nào được tạo. Hãy gõ `!teaser` trước."
    )
    return

  content_text = data.get("content_text", "").strip()
  raw_images = data.get("images", [])
  files_to_send = [
      discord.File(io.BytesIO(bytes(b)), filename=f"teaser_{idx+1}.jpg")
      for idx, b in enumerate(raw_images)
  ]
  embed = discord.Embed(description=content_text, color=discord.Color.blue())
  await ctx.send(content="@everyone", embed=embed, files=files_to_send)

  if os.path.exists(PENDING_TEASER_FILE):
    os.remove(PENDING_TEASER_FILE)


# ================= TỰ CẬP NHẬT REALTIME & XỬ LÝ TIN NHẮN =================
@bot.event
async def on_message(message: discord.Message):
  touch_gateway_activity()
  content = (message.content or "").strip()
  email_pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"

  if message.author.bot and "DRIVE ACCESS REQUEST" in content:
    m_item = re.search(
        r"\*\*📂 Item:\*\*\s*\[([^\]]+)\]\((https?://[^\)]+)\)", content
    )
    if m_item:
      item_name = m_item.group(1).strip()
      drive_link = m_item.group(2).strip()
      item_id = extract_drive_id(drive_link)
      if item_id:
        map_data = load_json(MESSAGE_MAP_FILE)
        pending_data = load_json(PENDING_UPLOAD_FILE)
        map_data[str(message.id)] = {
            "item_id": item_id,
            "item_name": item_name,
            "drive_link": drive_link,
        }
        pending_data[item_id] = {
            "item_name": item_name,
            "drive_link": drive_link,
        }
        save_json(MESSAGE_MAP_FILE, map_data)
        save_json(PENDING_UPLOAD_FILE, pending_data)
    return

  if message.author.bot and "EMAIL REGISTERED" in content:
    m_reg = re.search(
        r"EMAIL REGISTERED[\s\S]*?<@!?(\d+)>[\s\S]*?`([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)`",
        content,
    )
    if m_reg:
      user_data = load_user_emails()
      user_data[m_reg.group(1)] = m_reg.group(2).strip()
      save_user_emails(user_data)
    return

  if message.author.bot and "EMAIL UPDATED" in content:
    m_chg = re.search(
        r"EMAIL UPDATED[\s\S]*?<@!?(\d+)>[\s\S]*?\*\*📧 Current:\*\*\s*`([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)`",
        content,
    )
    if m_chg:
      user_data = load_user_emails()
      user_data[m_chg.group(1)] = m_chg.group(2).strip()
      save_user_emails(user_data)
    return

  if message.author.bot:
    return

  user_str_id = str(message.author.id)

  if (
      bot.user
      and message.guild
      and bot.user in message.mentions
      and is_admin_user(message.author, message.guild)
  ):
    target_members = [m for m in message.mentions if m.id != bot.user.id]
    target_roles = [r for r in message.role_mentions if not r.is_default()]
    if target_members and target_roles:
      try:
        await message.delete()
      except Exception:
        pass

      for target_mem in target_members:
        try:
          await target_mem.add_roles(*target_roles)
          await sync_member_welcome_progression(target_mem)
        except Exception as e:
          await message.channel.send(
              f"❌ Failed to assign role to {target_mem.mention}: {e}",
              allowed_mentions=discord.AllowedMentions.none(),
              delete_after=8,
          )
          return

      role_names = ", ".join(r.name for r in target_roles)
      member_names = ", ".join(m.display_name for m in target_members)
      await message.channel.send(
          f"✅ Assigned role {role_names} to {member_names}.",
          allowed_mentions=discord.AllowedMentions.none(),
          delete_after=6,
      )
      return

  if content.startswith("!"):
    match_custom_limit = re.match(r"^!(\d+)\s+<@!?(\d+)>$", content)
    if match_custom_limit and is_admin_user(message.author, message.guild):
      new_limit = int(match_custom_limit.group(1))
      target_uid = match_custom_limit.group(2)
      target_uid_int = int(target_uid)
      today_str = now_vn().date().isoformat()
      reset_left = get_resets_after_str()

      bonus_data = load_json(BONUS_FILE)
      bonus_data[target_uid] = new_limit
      save_json(BONUS_FILE, bonus_data)

      used_today = 0
      if (
          target_uid_int in user_limits
          and user_limits[target_uid_int]["date"] == today_str
      ):
        used_today = user_limits[target_uid_int]["count"]

      remaining_after_set = max(0, new_limit - used_today)
      limit_msg = (
          "🎟️ **APPROVAL LIMIT UPDATED**\n"
          f"> ** Updated by:** {message.author.mention}\n"
          f"> **👤 Member:** <@{target_uid}>\n"
          f"> **🔢 New limit:** `{new_limit}` approvals\n"
          f"> **⏳ Remaining approvals:** `{remaining_after_set} - resets after"
          f" {reset_left}`"
      )
      await message.reply(limit_msg)
      return

  if re.match(email_pattern, content):
    user_data = load_user_emails()
    if user_str_id in user_data:
      invalid_msg = (
          "❌ **INVALID EMAIL**\n"
          f"> **👤 Member:** {message.author.mention}\n"
          f"> **📧 Provided:** `{content}`\n"
          "> **⚠️ Reason:** Invalid email format or domain"
      )
      await message.reply(invalid_msg)
      return

    user_data[user_str_id] = content
    save_user_emails(user_data)

    registered_msg = (
        "✉️ **EMAIL REGISTERED**\n"
        f"> **👤 Member:** {message.author.mention}\n"
        f"> **📧 Registered email:** `{content}`"
    )
    await message.reply(registered_msg)
    return

  await bot.process_commands(message)


keep_alive()
token = os.environ["DISCORD_TOKEN"].strip()

while True:
  try:
    bot_ever_ready = False
    bot.run(token)
  except discord.errors.HTTPException as e:
    if e.status == 429:
      print(
          "⚠️ Dính 429 Too Many Requests, tạm nghỉ 15 phút rồi tự kết nối"
          " lại..."
      )
      time.sleep(900)
    else:
      print(f"⚠️ Lỗi HTTP {e.status}, thử lại sau 60s...")
      time.sleep(60)
  except Exception as e:
    print(f"⚠️ Lỗi kết nối: {e}, thử lại sau 60s...")
    time.sleep(60)
