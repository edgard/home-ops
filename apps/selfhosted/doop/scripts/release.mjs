import { createHash } from 'node:crypto'
import { copyFileSync, writeFileSync } from 'node:fs'

// doop-design/doop v0.19.0. Review privacy.mjs before advancing this pair.
const revision = '3449b7c3598aae241811f06cf0ebe7025542e30a'
const sha256 = '3f0b6bd0b01bb18961e173c37f7e61bd53283a2aa20457e7cbecc4ad66ed37ec'
const response = await fetch('https://codeload.github.com/doop-design/doop/tar.gz/' + revision,
  { signal: AbortSignal.timeout(90000) })
if (!response.ok) throw new Error('Release download failed: ' + response.status)
const archive = new Uint8Array(await response.arrayBuffer())
if (createHash('sha256').update(archive).digest('hex') !== sha256) throw new Error('Invalid release checksum')
writeFileSync('source.tgz', archive)
copyFileSync(process.execPath, 'node')
