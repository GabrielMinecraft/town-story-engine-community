# Characters

The easiest way: **tell Claude who you want** ("make a gym coach with a beard and a red shirt"). It runs everything
below for you. This page is for when you're curious, or want to use your own Roblox clothes.

**34 characters come ready to use.** See them all in `assets/cast_lineup.jpg`, or list them:

```
python make_video.py cast
```

## Way 1: Mix and match (easiest, no account, works offline)

Take a character and swap their shirt, pants, hair or skin with pieces from other characters:

```
python new_character.py coach --like dad --shirt-from principal --hair-from gary --skin brown --height 1.15
```

| option | what it does |
|---|---|
| `--like ben` | start from Ben |
| `--shirt-from mia` | wear Mia's shirt |
| `--pants-from dad` | wear Dad's pants |
| `--hair-from zoe` | Zoe's hair (and hats) |
| `--bald` | no hair or hat |
| `--skin tan` | light, fair, tan, brown, dark, yellow (classic Roblox), green, blue, or a colour like `#E0AC86` |
| `--height 1.15` | 1.0 = kid, 1.1-1.2 = grown-up |
| `--role "the coach"` | a note about who they are |
| `--variant-of dad` | another outfit/look of Dad (starts from Dad); listed with Dad on the Assets page and in `cast` |

Then see them: `python tools/cast_picture.py coach` (saves `cast_lineup.png`).

> Making characters needs **Roblox installed** on your computer (free from roblox.com/download), because the body
> shapes come from it. Making videos with the existing characters doesn't need it.

### Or click: the dashboard's New character button

On the dashboard (`python make_video.py dashboard`), open **Assets > Characters** and click **New character**. The
form runs `new_character.py` for you, then draws the new character's pictures, and their card opens when it's done.

- **Name**: small letters, numbers and `_`, starting with a letter. This is the name a video's cast uses.
- **Who they are**: a short note, like "the gym coach" (`--role`).
- **Start from**: the character they begin as (`--like`). Anything you don't change comes from them.
- **Variant of**: another outfit or look of an existing character (`--variant-of`), like `dad_beach` for dad. Picking
  one starts from that character and fills in the name (`dad_`); Assets groups the variant under them. Works with
  **Copy a Roblox user** too.
- **Skin**: one of the swatches or any colour (`--skin`). "Same" keeps the starting character's skin.
- **Shirt, Pants, Hair and hats**: keep them, take them from a cast member (`--shirt-from` and so on), or paste a
  Roblox catalog id (`--shirt`, `--pants`, `--hair`; for hair, a few ids separated by commas). **Bald** removes all
  hair and hats.
- **Height**: 1.0 is a kid, 1.1 to 1.2 a grown-up (`--height`).
- **Copy a Roblox user**: copies what that account wears (`--copy-user`); the other fields are then not used.

Catalog ids and copying a user need the free `ROBLOX_API_KEY` (Way 3 below); without it, those boxes are greyed out.
Your own clothing pictures and new outfits of an existing character are not on the form yet: ask Claude for those.

## Way 2: Your own clothing picture

If you have a Roblox shirt or pants template image (a .png, 585x559 pixels; you can draw your own):

```
python new_character.py sam --like ben --shirt my_shirt.png --pants my_pants.png
```

## Way 3: Use any Roblox item (needs a free Roblox API key)

Roblox only lets programs download clothing with a key. An **API key** is Roblox's official, safe way: it is NOT
your password, it can only do what you allow, and you can delete it any time.

> **Never give anyone your password or your browser "cookie" (.ROBLOSECURITY).** Anyone who asks for those, or a
> tool that needs them, can steal your account. This project never asks for them.

**Make the key (about 3 minutes):**

1. Go to **https://create.roblox.com/dashboard/credentials** and sign in to Roblox.
2. Click **Create API Key**.
3. Name it `town-story-engine`.
4. Under **Access Permissions**, open **Select API System**, pick **legacy-asset**, click **Add API System**, then
   in **Select Operations** tick **manage**.
5. Under **Security**, in **Accepted IP Addresses**, add `0.0.0.0/0` (means "from any computer"; or your own IP
   if you know it).
6. Pick an expiration date if you like, then click **Save & Generate Key**.
7. Click **Copy Key to Clipboard**. (You only see it once.)
8. Open the file **`keys.env`** in this folder (with Notepad), paste it after `ROBLOX_API_KEY=` so the line looks
   like `ROBLOX_API_KEY=abc123...`, and save. **Don't paste it into a chat.**

It must be a key on **your own** account (keys made for a group don't work for this).

**Use it:** the catalog id is the number in an item's web address: roblox.com/catalog/**6456894334**/Cool-Shirt

```
python new_character.py sam --like ben --shirt 6456894334 --pants 6460587931 --hair 119537025570923
python new_character.py sam --copy-user SomeRobloxName      # copies what that account is wearing
```

**If it says "refused the API key":** check step 4 (legacy-asset, manage) and step 5 (IP addresses), and that the
key hasn't expired. Delete the key at the same page any time to turn it off.

## Way 4: Import your own avatars from a Roblox Studio export

Export your avatars from Roblox Studio as one OBJ (`character.obj` plus a `textures/` folder of `<material>_diff.png`
files), then:

```
python tools/import_obj_avatars.py <that folder> --prefix pa
```

Each avatar becomes `assets/avatars_classic/pa01`, `pa02`... (blocky R6 parts the engine animates; A-pose arms are
turned straight down; hair, hats and layered clothes come along). A classic head gets its face moved onto the
engine's face layout, so expressions work; any other head keeps its own face and never changes expression
(`"fixed_face"`). Only import avatars that are yours. (From noahchowdhury963-hue's fork.)

## Where characters live

- `avatars_classic/<name>.json`: the recipe (skin colours, shirt, pants, accessories). A version of another
  character (say a `dad` in a raincoat you made with `new_character.py --like dad`) has `"variant_of": "dad"` so
  it's grouped with them.
- `assets/avatars_classic/<name>/`: the built character the renderer uses.

## Mascot-style characters

A recipe can go past the classic Roblox body (a big round head with ears, a short body, faces of its own). Edit the
recipe, then rebuild with `python -c "import build_avatar; build_avatar.build('avatars_classic/<name>.json',
out_root='assets/avatars_classic')"`:

- `"faces": "assets/generated/faces_<name>"`: the character's own expressions (same names as
  `assets/generated/faces`), used instead of the shared ones (`shadow` has its own, in
  `assets/generated/faces_shadow`).
- `"head": {"shape": "ball", "size": [w, h, d], "ears": {...}, "acc_scale": k}`: a round head with the face on its
  front half; `ears` builds cat ears into it (pink insides from the face images' corner swatch); `acc_scale` grows
  hats and other head accessories with it.
- `"scale": 0.667`: drawn this size from the feet in every video (a short body under a big head: build the head
  bigger by 1/scale). Framing and `check` use the drawn size. A plan's `"scales"` still overrides it.
- `"acc_fit": {"<id>": {"scale": k, "move": [in, up, forward]}}`: resize and nudge a left/right accessory pair.

Keep the head under door size: the narrowest doorway is 3.4 wide and doors are 7.5+ tall.
- `assets/cache/`: downloaded Roblox files (everything the bundled characters need is already here).
