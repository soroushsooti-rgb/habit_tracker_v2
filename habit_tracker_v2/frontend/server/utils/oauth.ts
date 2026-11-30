import { createHash, randomBytes } from 'node:crypto'
import type { H3Event } from 'h3'

export function createOAuthFlow(event: H3Event) {
  const { clientId, callback } = settings(event)
  if (!clientId) throw createError({ statusCode: 503, statusMessage: 'Configure NUXT_OAUTH_CLIENT_ID first' })
  const state = randomBytes(32).toString('base64url')
  const verifier = randomBytes(32).toString('base64url')
  const params = new URLSearchParams({
    client_id: clientId, redirect_uri: callback, response_type: 'code', scope: 'all',
    state, code_challenge: createHash('sha256').update(verifier).digest('base64url'),
    code_challenge_method: 'S256',
  })
  return { params, state, verifier }
}

export async function exchangeOAuthCode(event: H3Event, code: string, verifier: string) {
  const { clientId, callback, cookie } = settings(event)
  const result = await callFrappe<{ access_token?: string, expires_in?: number }>(
    event, oauthPrefix + 'get_token', {
      body: new URLSearchParams({
        grant_type: 'authorization_code', client_id: clientId, redirect_uri: callback,
        code, code_verifier: verifier,
      }),
    },
  )
  if (!result.access_token || typeof result.expires_in !== 'number' || !Number.isFinite(result.expires_in) || result.expires_in < 1) {
    throw createError({ statusCode: 502, statusMessage: 'Frappe did not issue an access token' })
  }
  setCookie(event, accessCookie, result.access_token, { ...cookie, maxAge: result.expires_in })
}
