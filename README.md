# Avatar list for the VRChat world

This repo is the avatar list for the world's avatar picker. Edit it here on GitHub
and the world picks up the change. You don't need to re-upload the world.

## The easy way: the web editor

Open **https://YOURNAME.github.io/REPO/editor/** (your Pages address with `editor/` on the end).
It shows your avatars as cards grouped by base. Click a card to edit it, drag cards between
groups, add avatars and pictures, then press **Save**. Saving makes one commit to this repo,
and the world updates a few minutes later.

The first time, it asks for a GitHub access token:

1. Go to GitHub > Settings > Developer settings > Fine-grained tokens > **Generate new token**.
2. Pick an expiration date.
3. **Repository access:** Only select repositories, then pick this repo.
4. **Permissions:** Repository permissions, then **Contents: Read and write**.
5. Generate it and paste it into the editor.

The token stays in that browser only. Use **Sign out** to remove it. Anyone can open the editor
page, but without a token they can't change anything.

## Editing avatars.json by hand

1. Open **avatars.json** and click the pencil icon to edit.
2. Add a line to the `"avatars"` list:

   ```json
   { "name": "Blue Rusk", "base": "Rusk", "id": "avtr_xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "author": "you", "quest": true, "image": "blue-rusk.png" },
   ```

   | field    | what it is |
   |----------|------------|
   | `name`   | shown on the card |
   | `base`   | which list on the left it goes in. A new base name makes a new list button. |
   | `id`     | the avatar's ID (`avtr_...`). **The avatar must be public.** |
   | `author` | optional, shown under the name |
   | `quest`  | `false` hides it for Quest/mobile players (use it for PC-only avatars) |
   | `image`  | a file in the `thumbs/` folder. Leave it `""` to use `thumbs/<avatar id>.png` |

   Every line needs a comma after it, **except the last one** in the list.
3. Click **Commit changes**.

## Adding a thumbnail

Open the `thumbs/` folder, then use **Add file > Upload files**. Any PNG, JPG or WEBP works.
Images are cropped to 4:3, which matches VRChat's own avatar thumbnails.

## Ordering

* Bases show on the left in the order of the `"bases"` list. Bases you didn't list go at the end.
* Avatars show in the order they appear in `"avatars"`.

## After you commit

The **Actions** tab shows a "Publish avatar list" run. When it turns green (about a minute),
the new list is live. If it turns red, open it to see which line is wrong. Until you fix it,
the world keeps using the last good list.

GitHub Pages caches files for up to 10 minutes. The picker re-checks the list every 10 minutes
while people are in the world, and only changes if something did. It keeps the base you're
looking at and your scroll position. Press **Refresh** on the picker to check right away.
The site's own page shows a preview of the whole list.

## One-time setup

1. **Settings > Pages > Build and deployment > Source:** choose **GitHub Actions**.
2. The repo must be **public**, unless you have a paid GitHub plan.
3. Push once, or run the workflow from the Actions tab. The site's address is shown in Settings > Pages.
4. Paste that address into **Tools > Avi Picker** in Unity.

## Limits

* Up to 1280 avatars (16 thumbnail pages of 80). VRChat downloads one image every 5 seconds,
  so with lots of pages, the later thumbnails show up after a little while.
* Players without a Quest-compatible version of an avatar can't switch to it on Quest.
  Mark those avatars `"quest": false`.
