# claude-carry: continue Claude Code desktop sessions after switching accounts

**Claude desktop sessions missing after you switched accounts?** They're still on your
Mac. `claude-carry` finds the Claude Code sessions from every account you've used there
and opens the one you pick under the account you're signed in to now.

It's useful when you hit a usage limit and want to resume the same conversation on
your other Claude account, or when the Code tab's sidebar is empty after you sign in
with a different one.

- **Finds sessions fast:** fuzzy search by title or folder, or search inside messages
- **Works by asking Claude:** includes an optional skill, so you don't have to remember the command
- **Leaves the app's data alone:** only reads its session lists, and Claude Code does the opening
- **One small Python file:** nothing else to install

This is an unofficial tool. It isn't made or supported by Anthropic.

## Requirements

- macOS with the Claude desktop app
- Claude Code 2.1.285 or later (`claude --version`)
- Python 3.9 or later
- Optional: [fzf](https://github.com/junegunn/fzf), for a searchable list with previews

## Install

```bash
git clone https://github.com/Anup30giri/claude-carry.git
cd claude-carry
./install.sh
```

This copies one file to `~/.local/bin/claude-carry`. To uninstall, delete that file.

### Let Claude remember it for you

```bash
./install.sh --skill
```

This also adds a skill to `~/.claude/skills/claude-carry`, for every project. In a new
session, say "I hit my limit, continue my checkout session" or type `/claude-carry`.
Claude finds the session and opens it, or gives you the command to run. To remove the
skill, delete that folder.

## Use

1. Switch accounts in the desktop app.
2. Sign the terminal in to the same account. It has its own sign-in:
   ```bash
   claude auth login
   ```
3. Pick a session:
   ```bash
   claude-carry
   ```

Add words to narrow the list by title or folder, such as `claude-carry shop checkout`.
If nothing matches exactly, it shows the closest sessions, so `chekout` still works.

With fzf, type in the picker to search as you go. It's fuzzy: `ordpay` finds "Order
details payment", and the best match comes first. Without fzf, type words at the
prompt to search the list.

`[here]` means the current account already lists the session. `[limit]` means it
stopped at a usage limit.

| Option | What it does |
| --- | --- |
| `-s TEXT`, `--search TEXT` | Only sessions whose messages contain the exact text |
| `-d N`, `--days N` | Only sessions active in the last N days |
| `-n N`, `--limit N` | Show up to N sessions (default 25, or all in the fzf picker) |
| `--limited` | Only sessions that stopped at a usage limit |
| `--elsewhere` | Hide sessions the current account already lists |
| `--archived` | Include archived sessions |
| `--open ID` | Open one session by its ID, without the picker |
| `--terminal` | Continue in the terminal, not the desktop app |
| `--no-fzf` | Use the numbered list even if fzf is installed |
| `--dry-run` | Print the command instead of running it |
| `--list`, `--json` | Print the list and exit |

In the numbered list, type `p 3` to preview session 3 before you open it.

## How it works

- Conversations are saved in `~/.claude/projects`, whichever account you used.
- The desktop app keeps a separate list of sessions for each account in
  `~/Library/Application Support/Claude/claude-code-sessions`.
- `claude-carry` reads those lists, then runs Claude Code's own
  `claude --desktop --resume <id>`. The app adds the session to your current sidebar.

It never writes to the app's files, never reads passwords or sign-in tokens, and
makes no network requests of its own. It reads `~/.claude.json` only to see which
account is signed in.

## Good to know

- Both accounts use the same saved conversation, so don't run it from both at once.
  The tool asks first if a conversation changed in the last two minutes.
- When you continue a conversation, its contents are sent to Claude under the new
  account. Check that this is allowed before moving work between a company account
  and a personal one.
- If the accounts belong to different organizations, Claude can't use its earlier
  [thinking](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking)
  from the conversation. Your messages and files are unaffected, but the next replies
  may be slower and use more tokens, most noticeably in long sessions. The thinking
  isn't deleted: it works again when you resume under the original organization.
- Connectors may need to be set up again under the new account.
- The app's list format isn't documented, so an app update could break this tool.
  `claude --resume` in the project folder would still find your conversations.
- It only finds sessions saved on this Mac, not cloud or SSH sessions.

## Tests

```bash
python3 -m unittest discover -s tests
```

## License

MIT
