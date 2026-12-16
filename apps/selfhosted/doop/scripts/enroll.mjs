import { readFileSync } from 'node:fs'

// Run once through kubectl exec -i, using a private pipe from 1Password.
// Better Auth's server API creates an ordinary user without enabling signup.
try {
  const { email, password } = JSON.parse(readFileSync(0, 'utf8'))
  if (!email || typeof password !== 'string' || password.length < 16) throw new Error()
  const { initDb } = await import(process.cwd() + '/server/db/index.ts')
  const auth = await import(process.cwd() + '/server/auth.ts')
  await initDb()
  auth.initAuth()
  // The standalone process has no live room store for the onboarding demo.
  delete auth.auth.options.databaseHooks.user.create.after
  await auth.auth.api.createUser({ body: { email, password, name: email.split('@')[0], role: 'user' } })
  console.log('Doop account created.')
  process.exit(0)
} catch {
  console.error('Enrollment failed. Check the input, database and whether the account already exists.')
  process.exit(1)
}
