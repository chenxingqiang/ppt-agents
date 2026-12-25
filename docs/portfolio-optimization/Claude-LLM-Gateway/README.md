# Claude-LLM-Gateway — Ready Kit optimization (2026-12-25)

Portfolio queue: **#2 flagship** after `ppt-agents` (see `docs/cleanup/PORTFOLIO_RD_SNAPSHOT.md`).

## Shipped in this pass

| Deliverable | Purpose |
|-------------|---------|
| `claude-llm-gateway ready` | One-command preflight + `gateway-ready-report.json` |
| `src/ready-check.js` | Checks: `.env`/key, model catalog, optional `/health` |
| `docs/PRODUCT_WEDGE.md` | Product wedge doc (mirrors Lecture Kit pattern) |
| `.github/workflows/ci.yml` | `npm run check` on push/PR |
| Unit + CLI integration tests | `test/unit/ready-check.test.js`, extended `cli.test.js` |

## Apply on your machine

Cloud agent token cannot push to `chenxingqiang/Claude-LLM-Gateway` (403). Apply locally:

```bash
git clone https://github.com/chenxingqiang/Claude-LLM-Gateway.git
cd Claude-LLM-Gateway
git checkout -b cursor/gateway-ready-kit-3bf5
git am /path/to/ppt-agents/docs/portfolio-optimization/Claude-LLM-Gateway/patches/*.patch
npm ci && npm run check
git push -u origin cursor/gateway-ready-kit-3bf5
gh pr create --title "Add Claude Code Ready Kit" --body "See docs/PRODUCT_WEDGE.md"
```

Or cherry-pick commit `26b9291` from agent branch if you import the bundle.

## Next high-leverage items (not in patch)

1. Honor client `req.body.model` when present in catalog (README contract).
2. Wire `updateModelPerformance` after completions (dashboard learning loop).
3. TraceSmith export hook on request UUID middleware (portfolio bundle).