export default defineEventHandler(async (event) => {
  privateResponse(event)
  const { cookie } = settings(event)
  const [state, verifier] = (getCookie(event, flowCookie) || '').split('.')
  const query = getQuery(event)
  deleteCookie(event, flowCookie, cookie)
  if (!state || !verifier || query.state !== state || typeof query.code !== 'string' || query.error) {
    return sendRedirect(event, '/?auth=failed')
  }
  try {
    await exchangeOAuthCode(event, query.code, verifier)
  } catch {
    return sendRedirect(event, '/?auth=failed')
  }
  return sendRedirect(event, '/')
})
