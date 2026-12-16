import { readFileSync, writeFileSync } from 'node:fs'

// Stop on upstream drift. Personal canvases otherwise permit sharing even
// when all workspaces have link sharing turned off.
function replace(path, before, after) {
  const source = readFileSync(path, 'utf8')
  if (source.split(before).length !== 2) throw new Error(`Review private deployment policy in ${path}`)
  writeFileSync(path, source.replace(before, after))
}

replace('server/auth.ts', 'emailAndPassword: {', 'emailAndPassword: { disableSignUp: true,')
replace('shared/instanceSettings.ts', 'emailPasswordSignup: true,', 'emailPasswordSignup: false,')
replace('server/workspaces.ts',
  "  if (!workspaceId) return true\n  return records.get(workspaceId)?.linkSharing !== 'off'",
  '  return false')

// Skip the ownerless demo. Only enrolled users create canvases.
replace('server/index.ts', '\nseed()\n', '\n')

// Doop logs password reset links in lieu of delivery when SMTP is absent.
replace('server/mailer.ts', /if \(!transport\) \{\n    console\.log\([\s\S]*?\n  \}/, 'if (!transport) return')

// A copied frame preview URL must enforce the same access as the canvas.
const assets = 'server/routes/assets.ts'
replace(assets, "import { store } from '../store.ts'", "import { requireFrame } from '../middleware/canvasAccess.ts'")
replace(assets, 'const frame = store.getFrame(id)\n    if (!frame) return res.status(404).end()',
  `const session = await auth.api.getSession({ headers: fromNodeHeaders(req.headers) })
    if (!session) return res.status(401).end()
    req.user = session.user
    const frame = await requireFrame(req, res, id, 'view')
    if (!frame) return`)
replace(assets, "'public, max-age=60'", "'private, no-store'")
