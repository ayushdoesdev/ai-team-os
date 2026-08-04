# Screenshots

These PNGs are captured from the running Next.js app in demo mode.

| File | Screen |
|------|--------|
| `01-login.png` | Login |
| `02-dashboard.png` | Dashboard |
| `03-project.png` | Project page |
| `04-kanban.png` | Kanban board |
| `05-chat.png` | AI team chat |
| `06-settings.png` | Settings |
| `07-mobile.png` | Mobile dashboard |

## Refresh screenshots

```bash
cd frontend && npm run build && npm run start -- -p 3000
# other terminal:
NODE_PATH=frontend/node_modules node scripts/capture-screenshots.cjs
```

Replace any image with a higher-fidelity capture from your deployed environment when ready.
