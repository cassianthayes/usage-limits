# OpenCode Go Usage KDE widget

A KDE Plasma 6 panel widget showing OpenCode Go usage for the rolling 5-hour,
weekly, and monthly windows:

```text
12%, 34%, 56%
```

Percentages are the share of each allowance already used. Hover the widget for
reset times in local time; the full popup shows the same details. `LIMIT` means
OpenCode has marked that window as rate-limited.

The widget calls OpenCode's Go usage endpoint,
`https://opencode.ai/zen/go/v1/usage`, with your OpenCode Console API key. The
key is sent only to `opencode.ai`. This endpoint is not part of OpenCode's
documented public API, so its response may change.

## Install

Requires KDE Plasma 6, Python 3, and an OpenCode Go subscription.

```sh
kpackagetool6 --type Plasma/Applet --install plasmoid
# after editing an existing install:
# kpackagetool6 --type Plasma/Applet --upgrade plasmoid
```

Then right-click a panel, choose **Add Widgets…**, and add **OpenCode Go Usage**.
The widget refreshes once per minute.

If you installed the earlier Codex version, remove that widget first. Its
package id was `org.codex.usage`; this one is `org.opencode.go.usage`.

## API key

Get a key from the OpenCode Console Go page, then run:

```sh
python3 plasmoid/contents/code/usage.py --set-key
```

The prompt hides input. The key is saved to
`~/.config/opencode-go-usage/config.json` with mode `0600`, and the command
verifies it against the usage endpoint.

If your key needs a workspace/org id, add it with:

```sh
python3 plasmoid/contents/code/usage.py --set-org
```

The org id is the segment after `/console/` in the OpenCode Console URL.

Environment variables take precedence: `OPENCODE_GO_API_KEY` or
`OPENCODE_API_KEY`, plus optional `OPENCODE_GO_ORG_ID` or `OPENCODE_ORG_ID`.

Check the raw response without the widget:

```sh
python3 plasmoid/contents/code/usage.py
```
