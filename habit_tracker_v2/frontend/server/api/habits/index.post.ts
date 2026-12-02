
export default defineEventHandler(async (event) => {
  privateResponse(event)
  requireSameOrigin(event)

  const token = requireToken(event)
  const body = await readBody(event)

  let method: string
  let payload: Record<string, unknown>

  switch (body?.action) {
    case 'create':
      method = 'api.create_habit'
      payload = {
        habit_name: body.habit_name,
        description: body.description,
        frequency: body.frequency,
        daily_time: body.daily_time,
        weekly_days: JSON.stringify(body.weekly_days ?? []),
        monthly_days: JSON.stringify(body.monthly_days ?? []),
      }
      break

    case 'active':
      method = 'api.update_habit'
      payload = {
        habit_name: body.habit_name,
        is_active: body.is_active,
      }
      break

    case 'check':
      method = 'tracking.set_check'
      payload = {
        habit_name: body.habit_name,
        checked: body.checked,
      }
      break

    case 'delete':
      method = 'tracking.delete_habit'
      payload = {
        habit_name: body.habit_name,
      }
      break

    default:
      throw createError({
        statusCode: 400,
        statusMessage: 'Invalid habit action',
      })
  }

  await callFrappe(event, 'habit_tracker_v2.' + method, {
    body: payload,
    token,
  })

  try {
    const result = await callFrappe<{ message: unknown }>(
      event, 'habit_tracker_v2.tracking.get_state', { token },
    )
    return result.message
  } catch {
    return null
  }
})
