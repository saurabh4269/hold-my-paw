# Bear images (FLUX.2-pro on Azure AI Foundry, 1024x1152, generated 2026-12-15)

One original bear (no real toy or brand), made in a chain so every state is the same bear:

| File | Made from | Prompt |
|---|---|---|
| `alt/rest-a.jpg` | text only | `bear-rest.txt` |
| `bear-released.jpg` | edit of `alt/rest-a.jpg` | `bear-rest-v2.txt` (paw raised, LED dot unlit) |
| `bear-held-lit.jpg` | edit of `bear-released.jpg` | `bear-held.txt` (a child's hand holds the paw, LED glows) |
| `bear-held-unlit.jpg` | edit of `bear-held-lit.jpg` | `bear-held-dark.txt` (hand still holding, LED off: the gate-killed moment) |

`alt/` keeps the unused variants. `ui/v2/gen-image.sh PROMPT OUT.jpg [REF.jpg]` re-runs a prompt (reads the key from `~/.config/azure-burst/foundry.env`; never prints it).

Added for the bedtime ending: `bear-night.jpg`, an edit of `bear-released.jpg` with `bear-night.txt`
(same bear on a pillow at night, paw light dark). Only used for the paw-down state with `?theme=night`.
