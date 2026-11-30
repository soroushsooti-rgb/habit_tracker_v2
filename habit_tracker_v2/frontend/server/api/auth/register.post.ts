export default defineEventHandler(async (event) => {
  privateResponse(event)
  requireSameOrigin(event)
  const body = await readBody(event)
  if (typeof body?.full_name !== 'string' || typeof body?.email !== 'string' || typeof body?.password !== 'string') {
    throw createError({ statusCode: 400, statusMessage: 'Invalid registration data' })
  }
  return callFrappe(event, 'habit_tracker_v2.api.register_user', {
    body: { full_name: body.full_name, email: body.email, password: body.password },
  })
})
