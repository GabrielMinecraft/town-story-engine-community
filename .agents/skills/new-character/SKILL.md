---
name: new-character
description: Make a new character for town story videos in simple steps: mix clothes, hair and skin from the bundled cast (no account needed), use their own clothing picture, or use any Roblox catalog item or account with a free Roblox API key. Use when the user wants a new character, different clothes, a coach/robot/etc. that isn't in the cast, or their own Roblox avatar.
---

# Make a new character

Everything is explained for beginners in `CHARACTERS.md`. You run the commands; the user just describes who they want.
For advanced users (`python settings.py level`), also show the `new_character.py` command and flags you use, and
offer the options (`--like`, `--shirt-from`/`--hair-from` mixes, catalog ids with `ROBLOX_API_KEY`) instead of
picking for them. At intermediate, keep the beginner's plain words but offer the same choices in them ("start from
someone like Mia, or mix a shirt and hair from two people?"), your pick first.

**Would they rather click?** Beginners can make one on the dashboard: **Assets > Characters > New character** (start it
with `python make_video.py dashboard` in the background if it isn't running). It covers way A (mix and match), catalog
ids and copying a Roblox user; it doesn't take clothing pictures (way B) or variants (`--variant-of`), so do those here.

## 1. See who exists

`python make_video.py cast` lists names. The picture is `assets/cast_lineup.jpg` (look at it yourself to pick
clothes/hair to mix, and show the user if they want to choose).

## 2. Finding clothes: catalog, then cast, then make your own

For each piece the character needs (shirt, pants, hair, hats, accessories), look in this order:

1. **The Roblox catalog** (way C): search it for the piece that matches the brief. Searching needs no key:
   `search(keyword, sub)` in `tools/classic_cast.py` (sub 56 = shirts, 57 = pants; it retries on rate limits), and
   each hit's thumbnail is public (`thumbnails.roblox.com/v1/assets?assetIds=<id>&size=420x420&format=Png`). Getting
   the template itself (`template(id, ...)`) and wearing the item need `ROBLOX_API_KEY`; if it isn't set, say so,
   offer the key setup, and carry on with step 2 meanwhile.
2. **The cast** (way A): look at `assets/cast_lineup.jpg` for someone already wearing something close, and borrow it
   with `--shirt-from` / `--pants-from` / `--hair-from`.
3. **Make your own** (way B) only if both fail: draw a 585x559 shirt or pants template PNG (PIL is fine), save it next
   to the character's files, and pass it with `--shirt` / `--pants`. Say which pieces you made yourself.

Pieces can come from different steps (catalog pants + a cast shirt + a home-made logo shirt). In the summary, say
where each piece came from.

## 3. The three ways

**A. Mix and match (always works, offline, no account).** Start from someone close, then swap pieces:

```
python new_character.py coach --like dad --shirt-from principal --pants-from jax --hair-from gary --skin brown --height 1.15 --role "the gym coach"
```

- `--like` = start from this person. `--shirt-from`, `--pants-from`, `--hair-from` copy that piece from someone else.
- `--skin`: light, fair, tan, brown, dark, yellow (classic Roblox), green, blue, or a colour like `#E0AC86`.
- `--bald` removes hair and hats. `--height`: 1.0 kid, 1.1-1.2 grown-up.

**B. Their own clothing picture.** A Roblox shirt or pants template image (.png, 585x559) they made or downloaded:

```
python new_character.py sam --like ben --shirt path/to/shirt.png --pants path/to/pants.png
```

**C. Any Roblox item, or copy a Roblox account's look.** Needs a free Roblox API key in `keys.env`
(`ROBLOX_API_KEY=`). If they don't have one, walk them through CHARACTERS.md section "Use any Roblox item" one step
at a time. They paste the key into keys.env themselves; never into the chat. Then:

```
python new_character.py sam --like ben --shirt <catalog id> --pants <id> --hair <id>
python new_character.py sam --copy-user <RobloxUsername>
```

A catalog id is the number in the item's web address: roblox.com/catalog/**6456894334**/...

Never ask for a Roblox password or a browser cookie, and refuse if someone offers one. The API key is the safe way.

## 4. Show them

```
python tools/cast_picture.py <name>
```

That saves `cast_lineup.png` in the main folder. Look at it yourself and show the user. If they like it, also
refresh the full cast picture: `python tools/cast_picture.py` then copy it over `assets/cast_lineup.jpg`
(convert with PIL: RGB, half size, JPEG quality 85).

## If it fails

- "not bundled ... add a free ROBLOX_API_KEY": that item isn't included; use way A/B, or set up the key (C).
- "Roblox install not found": making characters needs Roblox installed (free from roblox.com/download). Videos with
  existing characters work without it.
- "Roblox refused the API key": the key needs the **legacy-asset:manage** permission, may be expired, or its IP
  allowlist doesn't include their computer. See CHARACTERS.md.
