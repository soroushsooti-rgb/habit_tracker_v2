import type { H3Event } from 'h3'

export const accessCookie = 'habit_v2_access'
export const flowCookie = 'habit_v2_oauth'
export const oauthPrefix = 'frappe.integrations.oauth2.'

export function settings(event: H3Event) {
  const config = useRuntimeConfig(event)
  const origin = new URL(config.appUrl).origin
  const frappe = new URL(config.frappeUrl)
  const upstream = new URL(config.frappeInternalUrl || config.frappeUrl)
  return {
    origin, frappe, upstream, clientId: config.oauthClientId,
    callback: new URL('/api/auth/callback', origin).href,
    cookie: { httpOnly: true, sameSite: 'lax' as const, secure: origin.startsWith('https:'), path: '/api' },
  }
}

export function privateResponse(event: H3Event) {
  setResponseHeader(event, 'Cache-Control', 'no-store')
}

export function requireSameOrigin(event: H3Event) {
  if (getHeader(event, 'origin') !== settings(event).origin) {
    throw createError({ statusCode: 403, statusMessage: 'Invalid request origin' })
  }
}

export async function callFrappe<T>(
  event: H3Event, method: string,
  options: { body?: Record<string, unknown> | URLSearchParams, token?: string } = {},
) {
  const { frappe, upstream } = settings(event)
  const url = new URL('/api/method/' + method, upstream)
  const headers: Record<string, string> = { Host: frappe.host, 'X-Frappe-Site-Name': frappe.hostname }
  if (options.token) headers.Authorization = 'Bearer ' + options.token
  if (options.body instanceof URLSearchParams) headers['Content-Type'] = 'application/x-www-form-urlencoded'
  try {
    return await $fetch<T>(url.href, {
      method: options.body ? 'POST' : 'GET', headers, body: options.body,
      redirect: 'error', retry: 0, timeout: 8000,
    })
  } catch (error: any) {
    const status = error.response?.status
    if (options.token && status === 401) deleteCookie(event, accessCookie, settings(event).cookie)
    throw createError({
      statusCode: status >= 400 && status < 500 ? status : 502,
      statusMessage: status >= 400 && status < 500 ? 'Frappe rejected the request' : 'Frappe unavailable',
    })
  }
}

export function requireToken(event: H3Event) {
  const token = getCookie(event, accessCookie)
  if (!token) throw createError({ statusCode: 401, statusMessage: 'Sign in required' })
  return token
}

export async function revoke(event: H3Event, token: string) {
  return callFrappe(event, oauthPrefix + 'revoke_token', {
    body: new URLSearchParams({ token, client_id: settings(event).clientId }),
  })
}
