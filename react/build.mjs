// Production build: copy the static files, then compile app.jsx into dist/app.js.
import { cpSync, rmSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { buildSync } from 'esbuild'

process.chdir(fileURLToPath(new URL('.', import.meta.url)))
rmSync('dist', { recursive: true, force: true })
cpSync('public', 'dist', { recursive: true })
buildSync({ entryPoints: ['app.jsx'], outfile: 'dist/app.js', logLevel: 'info' })
