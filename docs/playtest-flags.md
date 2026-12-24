# Playtest flags

Test builds (the village APK, and the editor) have a small **Flag** button at the top right,
left of the menu button. It is for Matt and other testers to report anything odd while playing, without
leaving the game. Code: `game/scripts/playtest/playtest_flags.gd`, `game/scripts/ui/flag_sheet.gd`,
wired in `square_screen.gd`. Tests: `game/tests/test_playtest_flags.gd`.

## Using it

1. Tap **Flag** (F9 on a keyboard). The game takes a screenshot of what is on screen and stops
   the player.
2. Type a note, or hold **Hold to talk** and say it (Deepgram, English or Spanish; needs the
   voice key that the Hablar button already uses). Speaking adds to the note.
3. Tap **Send** (or Enter). A note is optional: the screenshot and place alone are fine.

The red number on the button is how many flags are still waiting on the phone. Flags made
without signal are kept and go out on their own later (on start, after the next flag, and every
minute while any wait).

## What a flag files

One GitHub issue on `bikeboy480-commits/herencia`, label `playtest-flag`:

- title: `Flag: <first line of the note>`
- the note, the screenshot, and a table: build, section, screen, position, facing, game time,
  part of day, indoors, low fps, device, view size, UTC time, flag id; plus the person and
  dialogue node id when a conversation was open, or the sign id when one was being read.
  IDs and numbers only, no dialogue text.
- `tester`: the first name typed at setup, so flags from several phones can be told apart.
- the screenshot is committed to the `playtest-flags` branch as `flags/<flag id>.png` (the
  game makes the branch from main the first time). Nothing goes to main.

Claude picks them up with
`gh api "repos/bikeboy480-commits/herencia/issues?labels=playtest-flag&state=open"`
and reads a screenshot with
`gh api "repos/bikeboy480-commits/herencia/contents/flags/<id>.png?ref=playtest-flags"`.

The repository is public, so anyone can read a flag's note and see its screenshot. Keep private things
and sealed story out of notes.

## Setting up a phone

The village build opens the setup on its first start (later: Menu, **Tester setup**):

1. **Paste the code**: reads the copied text. The whole text message is fine, the game finds the
   code in it. **Later** skips it. A phone that already has a working token starts at step 2.
2. First name or a nickname (it shows on the public issue).
3. English under the Spanish, yes or no (the same setting as the English button in a talk).

Flags made before setup are kept on the phone and go out once the code is in.

The code comes from a phone that is already set up: Menu, **Copy setup code for another phone**,
then paste it in a text message. It holds the flags token (which can write to the
engine repo) and the Deepgram voice key, so send it only to people trusted with both. To end it,
delete the token on GitHub and the key at Deepgram.

## The first phone: the GitHub token

The game files issues with a fine-grained personal access token that can only touch this one
repository. Make it on github.com (works on the phone browser too):

1. Open https://github.com/settings/personal-access-tokens/new
2. Name: `Herencia flags`. Expiration: whatever you like (a year is fine).
3. Repository access: **Only select repositories**, pick `herencia`.
4. Permissions, Repository: **Contents: Read and write**, **Issues: Read and write**.
5. Generate, then copy the token (starts `github_pat_`).

Put it in the game one of two ways:

- **On the phone:** copy it, then Menu, **Tester setup**, **Paste the code**.
- **From the PC:** run `tools/android/Set-Flag-Key.bat` with the phone on USB.

The token is kept only in the game's private files on the phone (`user://playtest.cfg`). It is
never in git, the build, a flag, or chat. If GitHub refuses it, the sheet says so and flags keep
waiting until a new one is pasted in Tester setup.
