import { config } from 'zod'

// Zod would otherwise test whether eval is allowed, which the production Content Security
// Policy forbids and the browser reports. Imported first, before any schema exists.
config({ jitless: true })
