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
        except Exception as e:
          await message.channel.send(
              f"❌ Không thể cấp role cho {target_mem.mention}: {e}",
              allowed_mentions=discord.AllowedMentions.none(),
              delete_after=8,
          )
          return

      role_names = ", ".join(f"`{r.name}`" for r in target_roles)
      member_names = ", ".join(f"`{m.display_name}`" for m in target_members)
      await message.channel.send(
          f"✅ Đã cấp role {role_names} cho {member_names}.",
          allowed_mentions=discord.AllowedMentions.none(),
          delete_after=6,
      )
      return

  # 2) Lệnh đặt hạn mức trực tiếp: ![số] @user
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

  # 3) Đăng ký email
  email_pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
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


if __name__ == "__main__":
  keep_alive()
  discord_token = os.environ.get("DISCORD_TOKEN", "").strip()
  if not discord_token:
    raise RuntimeError("Thiếu biến môi trường DISCORD_TOKEN trên Render.")
  bot.run(discord_token)
