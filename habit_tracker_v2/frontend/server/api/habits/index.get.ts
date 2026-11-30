export default defineEventHandler(async (event) => {
  privateResponse(event)
  const token = requireToken(event)
  const result = await callFrappe(event, 'habit_tracker_v2.tracking.get_state', { token })
  return (result as { message: unknown }).message
})
