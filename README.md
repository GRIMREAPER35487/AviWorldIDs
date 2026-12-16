# Avatar list for the VRChat world

This repo is the avatar list for the world's avatar picker. The world shows each avatar
on a pedestal, and VRChat draws the avatar's own picture, so the list is just
**avatar IDs and the group each one goes in**. Edit it here and the world picks up the change.
You don't need to re-upload the world.

## The easy way: the web editor

Open **https://YOURNAME.github.io/REPO/editor/** (your Pages address with `editor/` on the end).
Your avatars appear in their groups. Click one to edit it, drag it to another group,
use **+ Add avatar** to add one (paste its ID or its vrchat.com link), then press **Save**.

The first time, it asks for a GitHub access token:

1. Go to GitHub > Settings > Developer settings > Fine-grained tokens > **Generate new token**.
2. Give it a name and pick an expiration date.
3. **Repository access:** Only select repositories, then pick this repo.
4. **Permissions:** Repository permissions, then **Contents: Read and write**.
5. Generate it and paste it into the editor.

The token stays in that browser only. Use **Sign out** to remove it. Anyone can open the editor
page, but without a token they can't change anything.

## Editing avatars.json by hand

Each avatar is one line in the `"avatars"` list:

```json
{ "name": "Blue Rusk", "base": "Rusk", "id": "avtr_xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx", "quest": true },
```

| field   | what it is |
|---------|------------|
| `id`    | the avatar's ID (`avtr_...`). **The avatar must be public.** |
| `base`  | the group it goes in on the left. A new name makes a new group. |
| `name`  | optional, shown under the avatar's picture |
| `quest` | `false` hides it for Quest/mobile players (use it for PC-only avatars) |

Every line needs a comma after it, **except the last one** in the list.
Groups show in the order of the `"bases"` list; groups you didn't list go at the end.

## After you save

The **Actions** tab shows a "Publish avatar list" run. When it turns green (about a minute),
the new list is live. If it turns red, open it to see which line is wrong. Until you fix it,
the world keeps using the last good list.

GitHub Pages caches files for up to 10 minutes. The picker re-checks the list every 10 minutes
while people are in the world, and players can press **Refresh** to check right away.

## One-time setup

1. **Settings > Pages > Build and deployment > Source:** choose **GitHub Actions**.
2. The repo must be **public**, unless you have a paid GitHub plan.
3. Paste the Pages address into **Tools > Avi Picker** in Unity.
