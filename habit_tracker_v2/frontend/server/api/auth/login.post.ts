import type { H3Event } from 'h3'
import { createCipheriv, createDecipheriv, randomBytes } from 'node:crypto'

const approvalCookie = 'habit_v2_approval'
const approvalKey = randomBytes(32)
const approvalLifetime = 180
type Approval = { session: string, csrf: string, params: string, state: string, verifier: string, expires: number }

function seal(approval: Approval) {
  const iv = randomBytes(12)
  const cipher = createCipheriv('aes-256-gcm', approvalKey, iv)
  return Buffer.concat([iv, cipher.update(JSON.stringify(approval)), cipher.final(), cipher.getAuthTag()]).toString('base64url')
}

function unseal(value: string): Approval | undefined {
  try {
    const payload = Buffer.from(value, 'base64url')
    const decipher = createDecipheriv('aes-256-gcm', approvalKey, payload.subarray(0, 12))
    decipher.setAuthTag(payload.subarray(-16))
    const approval: Approval = JSON.parse(Buffer.concat([decipher.update(payload.subarray(12, -16)), decipher.final()]).toString())
    if (approval.expires > Date.now()) return approval
  } catch {}
}

async function requestFrappe(event: H3Event, method: string, options: {
  params?: URLSearchParams
  body?: URLSearchParams
  session?: string
  csrf?: string
} = {}) {
  const { frappe, upstream } = settings(event)
  const url = new URL('/api/method/' + method, upstream)
  url.search = options.params?.toString() || ''
  const headers = new Headers({ Host: frappe.host, 'X-Frappe-Site-Name': frappe.hostname })
  if (options.session) headers.set('Cookie', options.session)
  if (options.csrf) headers.set('X-Frappe-CSRF-Token', options.csrf)
  try {
    return await fetch(url, {
      method: options.body ? 'POST' : 'GET', headers, body: options.body,
      redirect: 'manual', signal: AbortSignal.timeout(8000),
    })
  } catch {
    throw createError({ statusCode: 502, statusMessage: 'Frappe unavailable' })
  }
}

export default defineEventHandler(async (event) => {
  privateResponse(event)
  requireSameOrigin(event)
  const input = await readBody(event)
  const { callback, cookie } = settings(event)
  const pending = getCookie(event, approvalCookie)
  deleteCookie(event, approvalCookie, cookie)
  if (input?.decision === 'allow' || input?.decision === 'deny') {
    const approval = pending && unseal(pending)
    if (!approval) throw createError({ statusCode: 410, statusMessage: 'Sign in again' })
    const { session, csrf, params, state, verifier } = approval
    try {
      if (input.decision === 'deny') return { success: true }
      const response = await requestFrappe(event, oauthPrefix + 'approve', {
        params: new URLSearchParams(params), session, csrf, body: new URLSearchParams({ csrf_token: csrf }),
      })
      const location = response.headers.get('location')
      const redirect = location ? URL.parse(location) : null
      const code = redirect?.searchParams.get('code')
      if (!redirect || redirect.origin + redirect.pathname !== callback || redirect.searchParams.get('state') !== state || !code) {
        throw createError({ statusCode: 502, statusMessage: 'Frappe authorization failed' })
      }
      await exchangeOAuthCode(event, code, verifier)
      return { success: true }
    } finally {
      await requestFrappe(event, 'logout', { session, csrf, body: new URLSearchParams() }).catch(() => {})
    }
  }
  if (typeof input?.username !== 'string' || !input.username.trim() || typeof input?.password !== 'string' || !input.password) {
    throw createError({ statusCode: 400, statusMessage: 'Username and password are required' })
  }
  const { params, state, verifier } = createOAuthFlow(event)
  const login = await requestFrappe(event, 'login', {
    body: new URLSearchParams({ usr: input.username.trim(), pwd: input.password }),
  })
  if (!login.ok) {
    const statusCode = [401, 403].includes(login.status) ? 401 : login.status === 429 ? 429 : 502
    throw createError({ statusCode, statusMessage: statusCode === 401 ? 'Invalid credentials' : 'Frappe login unavailable' })
  }
  const result = await login.json().catch(() => ({}))
  if (result.verification || result.message === 'Password Reset') {
    throw createError({ statusCode: 409, statusMessage: 'Continue in Frappe' })
  }
  const session = login.headers.getSetCookie()
    .map((value) => value.split(';', 1)[0])
    .find((value) => /^sid=[A-Za-z0-9_-]+$/.test(value) && value !== 'sid=Guest')
  if (!session) throw createError({ statusCode: 401, statusMessage: 'Invalid credentials' })

  const authorization = await requestFrappe(event, oauthPrefix + 'authorize', { params, session })
  const csrf = authorization.ok
    ? (await authorization.text()).match(/<input\b[^>]*\bname="csrf_token"\s+value="([a-z0-9]+)"\s*>/i)?.[1]
    : undefined
  if (!csrf) throw createError({ statusCode: 409, statusMessage: 'Continue in Frappe' })
  setCookie(event, approvalCookie, seal({
    session, csrf, params: params.toString(), state, verifier, expires: Date.now() + approvalLifetime * 1000,
  }), { ...cookie, maxAge: approvalLifetime })
  return { requiresApproval: true }
})
