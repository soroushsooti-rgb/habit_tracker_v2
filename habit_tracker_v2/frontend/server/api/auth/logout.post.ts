export default defineEventHandler(async (event) => {
  privateResponse(event)
  requireSameOrigin(event)
  const token = getCookie(event, accessCookie)
  const { cookie } = settings(event)
  if (token) await revoke(event, token)
  deleteCookie(event, accessCookie, cookie)
  deleteCookie(event, flowCookie, cookie)
  return { success: true }
})
