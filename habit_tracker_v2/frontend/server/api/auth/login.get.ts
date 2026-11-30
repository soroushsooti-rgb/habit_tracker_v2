export default defineEventHandler((event) => {
  privateResponse(event)
  const { frappe, cookie } = settings(event)
  const { params, state, verifier } = createOAuthFlow(event)
  setCookie(event, flowCookie, state + '.' + verifier, { ...cookie, maxAge: 600 })
  const url = new URL('/api/method/' + oauthPrefix + 'authorize', frappe)
  url.search = params.toString()
  return sendRedirect(event, url.href)
})
