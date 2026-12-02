
<script setup lang="ts">
type Frequency = 'Daily' | 'Weekly' | 'Monthly'

type Habit = {
  name: string
  habit_name: string
  description: string
  frequency: Frequency
  daily_time?: string | null
  weekly_days: string[]
  monthly_days: number[]
  is_active: number
  checked: boolean
  can_check: boolean
  waiting_for_time: boolean
  completed_count: number
  target_count: number
  progress: number
  period_start: string
  period_end: string
}

type State = {
  user: string
  habits: Habit[]
  date: string
  refresh_after_ms: number
}

const labels: Record<Frequency, string> = {
  Daily: 'روزانه',
  Weekly: 'هفتگی',
  Monthly: 'ماهانه'
}

const weekdays = [
  { value: 'Saturday', label: 'شنبه' },
  { value: 'Sunday', label: 'یکشنبه' },
  { value: 'Monday', label: 'دوشنبه' },
  { value: 'Tuesday', label: 'سه‌شنبه' },
  { value: 'Wednesday', label: 'چهارشنبه' },
  { value: 'Thursday', label: 'پنجشنبه' },
  { value: 'Friday', label: 'جمعه' }
]

const monthDays = Array.from({ length: 31 }, (_, index) => index + 1)
const hours = Array.from({ length: 24 }, (_, index) => String(index).padStart(2, '0'))
const minutes = Array.from({ length: 60 }, (_, index) => String(index).padStart(2, '0'))

const state = ref<State>()
const busy = ref(false)
const loading = ref(true)
let scheduleTimer: ReturnType<typeof setTimeout> | undefined
let scheduleActive = false
let scheduleRefreshing = false

const deleteDialog = ref<HTMLDialogElement>()
const habitToDelete = ref<Habit>()

const notice = ref('')
const error = ref('')
const loginError = ref('')
const needsFrappeLogin = ref(false)

const credentials = reactive({
  username: '',
  password: ''
})

const registration = reactive({
  full_name: '',
  email: '',
  password: ''
})

const habit = reactive({
  habit_name: '',
  description: '',
  frequency: 'Daily' as Frequency,
  daily_hour: '08',
  daily_minute: '00',
  weekly_days: [] as string[],
  monthly_days: [] as number[]
})

// Overall progress
const activeHabits = computed(() =>
  state.value?.habits.filter(item => item.is_active) ?? []
)

const completedHabits = computed(() =>
  activeHabits.value.filter(item => item.checked).length
)

const totalActiveHabits = computed(() =>
  activeHabits.value.length
)

const overallProgress = computed(() => {
  if (totalActiveHabits.value === 0) return 0

  return Math.round(
    (completedHabits.value / totalActiveHabits.value) * 100
  )
})

const route = useRoute()

function status(cause: unknown) {
  return (cause as { statusCode?: number })?.statusCode
}

function weekdayLabel(day: string) {
  return weekdays.find(item => item.value === day)?.label ?? day
}

async function refresh(background = false) {
  const previous = state.value
  const canApply = () => !background ||
    (scheduleActive && !busy.value && state.value === previous)

  try {
    const next = await $fetch<State>('/api/habits', {
      method: 'GET',
      cache: 'no-store',
      headers: {
        'Cache-Control': 'no-cache',
        'Pragma': 'no-cache'
      }
    })
    if (canApply()) state.value = next
  } catch (cause) {
    if (status(cause) !== 401) throw cause
    if (canApply()) state.value = undefined
  }
}

function scheduleRefresh(delay = state.value?.refresh_after_ms ?? 5_000) {
  clearTimeout(scheduleTimer)
  if (scheduleActive && state.value) {
    scheduleTimer = setTimeout(refreshSchedule, Math.max(250, Math.min(delay, 300_000)))
  }
}

async function refreshSchedule() {
  if (!scheduleActive || !state.value) return
  if (busy.value || scheduleRefreshing) {
    scheduleRefresh(500)
    return
  }

  const previous = state.value
  scheduleRefreshing = true
  try {
    await refresh(true)
  } catch {
    return
  } finally {
    scheduleRefreshing = false
    if (state.value === previous) scheduleRefresh(5_000)
  }
}

function refreshVisibleSchedule() {
  if (document.visibilityState === 'visible') void refreshSchedule()
}

watch(state, () => scheduleRefresh())

onMounted(async () => {
  scheduleActive = true
  document.addEventListener('visibilitychange', refreshVisibleSchedule)

  if (route.query.auth === 'failed') {
    error.value = 'ورود تکمیل نشد. دوباره تلاش کنید.'
  }

  try {
    await refresh()
  } catch {
    error.value = 'ارتباط با سرور برقرار نشد.'
  } finally {
    loading.value = false
  }
})

onBeforeUnmount(() => {
  scheduleActive = false
  clearTimeout(scheduleTimer)
  document.removeEventListener('visibilitychange', refreshVisibleSchedule)
})

async function run(
  work: () => Promise<void>,
  fallback: string
) {
  if (busy.value) return

  busy.value = true
  error.value = ''
  notice.value = ''

  try {
    await work()
  } catch (cause) {
    if (status(cause) === 401 && state.value) {
      state.value = undefined
      error.value = 'اعتبار ورود تمام شده است. دوباره وارد شوید.'
    } else {
      error.value = fallback
    }
  } finally {
    busy.value = false
  }
}

function register() {
  return run(async () => {
    await $fetch('/api/auth/register', {
      method: 'POST',
      body: { ...registration }
    })

    Object.assign(registration, {
      full_name: '',
      email: '',
      password: ''
    })

    notice.value = 'حساب ساخته شد. حالا وارد شوید.'
  }, 'ثبت‌نام انجام نشد. ایمیل، گذرواژه و فعال بودن ثبت‌نام را بررسی کنید.')
}

async function login() {
  if (busy.value) return

  busy.value = true
  loginError.value = ''
  error.value = ''
  notice.value = ''
  needsFrappeLogin.value = false

  try {
    await $fetch('/api/auth/login', {
      method: 'POST',
      body: { ...credentials }
    })

    await $fetch('/api/auth/login', {
      method: 'POST',
      body: { decision: 'allow' }
    })

    await refresh()

    if (!state.value) {
      throw new Error('Missing authenticated state')
    }
  } catch (cause) {
    const code = status(cause)

    needsFrappeLogin.value = code === 409

    loginError.value = code === 401
      ? 'نام کاربری یا رمز عبور درست نیست.'
      : needsFrappeLogin.value
        ? 'برای تأیید دومرحله‌ای یا تغییر رمز، ورود را در Frappe ادامه دهید.'
        : code === 429
          ? 'تعداد تلاش‌ها زیاد است. کمی صبر کنید و دوباره امتحان کنید.'
          : 'ورود انجام نشد. دوباره تلاش کنید.'
  } finally {
    credentials.password = ''
    busy.value = false
  }
}

function change(
  body: Record<string, unknown>,
  done?: () => void
) {
  return run(async () => {
    const next = await $fetch<State | null>('/api/habits', {
      method: 'POST',
      body
    })

    if (next) state.value = next
    else scheduleRefresh(250)
    done?.()
  }, 'تغییر ذخیره نشد. دوباره تلاش کنید.')
}

function create() {
  if (
    habit.frequency === 'Weekly' &&
    habit.weekly_days.length === 0
  ) {
    error.value = 'حداقل یک روز از هفته را انتخاب کنید.'
    return
  }

  if (
    habit.frequency === 'Monthly' &&
    habit.monthly_days.length === 0
  ) {
    error.value = 'حداقل یک روز از ماه را انتخاب کنید.'
    return
  }

  return change(
    {
      action: 'create',
      habit_name: habit.habit_name,
      description: habit.description,
      frequency: habit.frequency,
      daily_time: habit.frequency === 'Daily'
        ? `${habit.daily_hour}:${habit.daily_minute}`
        : null,
      weekly_days: habit.frequency === 'Weekly'
        ? habit.weekly_days
        : [],
      monthly_days: habit.frequency === 'Monthly'
        ? habit.monthly_days
        : []
    },
    () => {
      Object.assign(habit, {
        habit_name: '',
        description: '',
        frequency: 'Daily' as Frequency,
        daily_hour: '08',
        daily_minute: '00',
        weekly_days: [],
        monthly_days: []
      })
    }
  )
}

function askToDelete(item: Habit) {
  habitToDelete.value = item
  deleteDialog.value?.showModal()
}

function confirmDelete() {
  const name = habitToDelete.value?.name

  deleteDialog.value?.close()

  if (name) {
    return change({
      action: 'delete',
      habit_name: name
    })
  }
}

function logout() {
  return run(async () => {
    await $fetch('/api/auth/logout', {
      method: 'POST'
    })

    state.value = undefined
    notice.value = 'از برنامه خارج شدید.'
  }, 'خروج انجام نشد. دوباره تلاش کنید.')
}
</script>

<template>
  <main dir="ltr" aria-label="Habit Tracker">

    <p v-if="loading" class="page-message" dir="rtl">
      در حال بارگیری…
    </p>

    <section v-else-if="!state" class="auth-forms">

      <form @submit.prevent="login">
        <h3>Login</h3>

        <div class="form-fields">
          <input
            v-model.trim="credentials.username"
            placeholder="username or email"
            aria-label="Username or email"
            autocomplete="username"
            required
          >

          <input
            v-model="credentials.password"
            type="password"
            placeholder="password"
            aria-label="Login password"
            autocomplete="current-password"
            required
          >

          <button :disabled="busy">
            {{ busy ? 'Please wait…' : 'Login' }}
          </button>
        </div>

        <p v-if="loginError" role="alert" class="panel-error" dir="rtl">
          {{ loginError }}
        </p>
      </form>

      <form @submit.prevent="register">
        <h3>Register</h3>

        <div class="form-fields">
          <input
            v-model.trim="registration.full_name"
            placeholder="full name"
            aria-label="Full name"
            autocomplete="name"
            required
            maxlength="140"
          >

          <input
            v-model.trim="registration.email"
            type="email"
            placeholder="email"
            aria-label="Email"
            autocomplete="email"
            required
          >

          <input
            v-model="registration.password"
            type="password"
            placeholder="password"
            aria-label="Password"
            autocomplete="new-password"
            minlength="8"
            required
          >

          <button :disabled="busy">
            Register
          </button>
        </div>
      </form>

      <p v-if="error" role="alert" class="panel-error" dir="rtl">
        {{ error }}
      </p>

      <p v-if="notice" role="status" class="panel-error" dir="rtl">
        {{ notice }}
      </p>

    </section>

    <template v-else>

      <div class="account-bar">
        <button :disabled="busy" @click="logout">
          Logout
        </button>

        <small>
          <bdi>{{ state.user }}</bdi>
          ·
          <time :datetime="state.date">
            {{ state.date }}
          </time>
        </small>
      </div>

      <!-- Create Habit Form -->

      <form
        class="habit-form form-fields"
        aria-label="Create habit"
        @submit.prevent="create"
      >

        <input
          v-model.trim="habit.habit_name"
          placeholder="Habit name"
          aria-label="Habit name"
          dir="auto"
          required
          maxlength="140"
        >

        <select v-model="habit.frequency" aria-label="Frequency">
          <option
            v-for="(label, key) in labels"
            :key="key"
            :value="key"
          >
            {{ label }}
          </option>
        </select>

        <div
          v-if="habit.frequency === 'Daily'"
          class="schedule-section"
        >
          <strong id="daily-time-label">ساعت انجام عادت (۲۴ ساعته)</strong>
          <div aria-labelledby="daily-time-label" role="group" dir="ltr">
            <select v-model="habit.daily_hour" aria-label="ساعت">
              <option v-for="hour in hours" :key="hour" :value="hour">{{ hour }}</option>
            </select>
            <span aria-hidden="true"> : </span>
            <select v-model="habit.daily_minute" aria-label="دقیقه">
              <option v-for="minute in minutes" :key="minute" :value="minute">{{ minute }}</option>
            </select>
          </div>
        </div>

        <!-- Weekly Days -->

        <div
          v-else-if="habit.frequency === 'Weekly'"
          class="schedule-section"
          dir="rtl"
        >
          <strong>روزهای هفته را انتخاب کن:</strong>

          <div class="weekday-grid">
            <label
              v-for="day in weekdays"
              :key="day.value"
              class="day-option"
            >
              <input
                v-model="habit.weekly_days"
                type="checkbox"
                :value="day.value"
              >
              <span>{{ day.label }}</span>
            </label>
          </div>

          <small>
            حداقل یک روز باید انتخاب شود.
          </small>
        </div>

        <!-- Monthly Days -->

        <div
          v-else-if="habit.frequency === 'Monthly'"
          class="schedule-section"
          dir="rtl"
        >
          <strong>روزهای ماه را انتخاب کن:</strong>

          <div class="month-day-grid">
            <label
              v-for="day in monthDays"
              :key="day"
              class="month-day-option"
              :class="{ selected: habit.monthly_days.includes(day) }"
            >
              <input
                v-model="habit.monthly_days"
                type="checkbox"
                :value="day"
              >
              <span>{{ day }}</span>
            </label>
          </div>

          <small>
            حداقل یک روز باید انتخاب شود.
          </small>
        </div>

        <input
          v-model.trim="habit.description"
          placeholder="Description (optional)"
          aria-label="Description"
          dir="auto"
          maxlength="2000"
        >

        <button :disabled="busy">
          Create habit
        </button>

      </form>

      <!-- Overall Progress -->

      <section
        class="overall-progress"
        aria-label="Overall habit progress"
      >

        <div class="overall-progress-header">
          <h3>پیشرفت کلی عادت‌ها</h3>
          <strong>{{ overallProgress }}%</strong>
        </div>

        <div
          class="overall-progress-track"
          role="progressbar"
          :aria-valuenow="overallProgress"
          aria-valuemin="0"
          aria-valuemax="100"
          :aria-label="`Overall progress ${overallProgress}%`"
        >
          <div
            class="overall-progress-fill"
            :style="{ width: `${overallProgress}%` }"
          ></div>
        </div>

        <div class="overall-progress-footer">
          <span>{{ completedHabits }} عادت انجام‌شده</span>
          <span>از {{ totalActiveHabits }} عادت فعال</span>
        </div>

      </section>

      <!-- Habit List -->

      <section class="habit-list" aria-label="My habits">

        <p v-if="error" role="alert" class="panel-error" dir="rtl">
          {{ error }}
        </p>

        <p v-if="!state.habits.length">
          No habits yet.
        </p>

        <ul v-else>

          <li
            v-for="item in state.habits"
            :key="item.name"
          >

            <div class="habit-row">

              <label>
                <input
                  type="checkbox"
                  :checked="item.checked"
                  :disabled="busy || (!item.can_check && !item.checked)"
                  @click.prevent="change({
                    action: 'check',
                    habit_name: item.name,
                    checked: !item.checked
                  })"
                >

                <bdi>{{ item.habit_name }}</bdi>
              </label>

              <small>
                {{ labels[item.frequency] }}

                <template v-if="!item.is_active">
                  · غیرفعال
                </template>
              </small>

              <button
                type="button"
                :disabled="busy"
                @click="askToDelete(item)"
              >
                Delete
              </button>

            </div>

            <div class="habit-details" dir="rtl">

              <small v-if="item.frequency === 'Daily'">
                ساعت: {{ item.daily_time?.slice(0, 5) || '—' }}
              </small>

              <template v-else-if="item.frequency === 'Weekly'">
                <small>روزهای انجام:</small>
                <span
                  v-for="day in item.weekly_days"
                  :key="day"
                  class="schedule-tag"
                >
                  {{ weekdayLabel(day) }}
                </span>
              </template>

              <template v-else>
                <small>روزهای انجام:</small>
                <span
                  v-for="day in item.monthly_days"
                  :key="day"
                  class="schedule-tag"
                >
                  {{ day }}
                </span>
              </template>

            </div>

            <small
              v-if="!item.can_check && !item.checked && item.is_active"
              class="schedule-warning"
              dir="rtl"
            >
              {{ item.waiting_for_time
                ? `تیک از ساعت ${item.daily_time?.slice(0, 5)} فعال می‌شود.`
                : 'امروز روز برنامه‌ریزی‌شده این عادت نیست.' }}
            </small>

            <p
              v-if="item.description"
              class="description"
              dir="auto"
            >
              {{ item.description }}
            </p>

          </li>

        </ul>

      </section>

      <!-- Delete Confirmation -->

      <dialog
        ref="deleteDialog"
        class="delete-dialog"
        dir="rtl"
        aria-labelledby="delete-question"
        @close="habitToDelete = undefined"
      >

        <p id="delete-question">
          از حذف این عادت و سابقهٔ آن مطمئن هستید؟
        </p>

        <p v-if="habitToDelete" class="delete-habit-name">
          <bdi>{{ habitToDelete.habit_name }}</bdi>
        </p>

        <div class="delete-actions">

          <button
            type="button"
            autofocus
            @click="deleteDialog?.close()"
          >
            خیر
          </button>

          <button
            type="button"
            :disabled="busy"
            @click="confirmDelete"
          >
            بله
          </button>

        </div>

      </dialog>

    </template>

  </main>
</template>

<style>
body {
  margin: 0;
  padding: 20px;
  background: #fef3e2;
  color: #2a1a0e;
}

.auth-forms,
.habit-form,
.habit-list,
.overall-progress {
  max-width: 900px;
  margin: 0 auto 20px;
  background: #2a1a0e;
  color: white;
}

.auth-forms,
.form-fields,
.account-bar,
.habit-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.auth-forms {
  justify-content: space-between;
  padding: 8px;
  align-items: flex-start;
}

.auth-forms form {
  min-width: 0;
}

.habit-form,
.habit-list {
  padding: 16px;
}

.account-bar {
  margin-bottom: 12px;
}

.form-fields input {
  max-width: 100%;
  box-sizing: border-box;
}

button {
  cursor: pointer;
}

button:disabled {
  cursor: default;
}

.page-message {
  max-width: 900px;
  margin: 0 auto;
}

.panel-error {
  flex-basis: 100%;
  margin: 8px 0;
}

.panel-error[role="alert"] {
  color: #ffb8b8;
}

.schedule-section {
  flex-basis: 100%;
  padding: 12px;
  border: 1px solid #705d4d;
  border-radius: 8px;
}

.schedule-section > strong,
.schedule-section > label {
  display: block;
  margin-bottom: 12px;
}

.schedule-section > small {
  display: block;
  margin-top: 10px;
  color: #e8d6c5;
}

.weekday-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(100px, 1fr));
  gap: 8px;
}

.day-option {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px;
  border: 1px solid #705d4d;
  border-radius: 6px;
  cursor: pointer;
}

.day-option input,
.month-day-option input {
  accent-color: #e6a65d;
}

.month-day-grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 6px;
}

.month-day-option {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 36px;
  border: 1px solid #705d4d;
  border-radius: 6px;
  cursor: pointer;
}

.month-day-option input {
  position: absolute;
  opacity: 0;
  pointer-events: none;
}

.month-day-option.selected {
  background: #e6a65d;
  color: #2a1a0e;
  border-color: #e6a65d;
  font-weight: bold;
}

.month-day-option:focus-within {
  outline: 2px solid white;
  outline-offset: 2px;
}

.overall-progress {
  box-sizing: border-box;
  padding: 18px;
  border-radius: 8px;
}

.overall-progress-header,
.overall-progress-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.overall-progress-header {
  margin-bottom: 14px;
}

.overall-progress-header h3 {
  margin: 0;
  font-size: 17px;
}

.overall-progress-header strong {
  font-size: 24px;
  color: #e6a65d;
}

.overall-progress-track {
  width: 100%;
  height: 12px;
  overflow: hidden;
  border-radius: 20px;
  background: #705d4d;
}

.overall-progress-fill {
  height: 100%;
  border-radius: inherit;
  background: #e6a65d;
  transition: width 0.25s ease;
}

.overall-progress-footer {
  margin-top: 10px;
  font-size: 13px;
  color: #e8d6c5;
}

.habit-list li + li {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #705d4d;
}

.habit-row label,
.description,
.delete-habit-name {
  overflow-wrap: anywhere;
}

.habit-details {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin: 8px 0;
  color: #e8d6c5;
}

.schedule-tag {
  padding: 3px 8px;
  border-radius: 5px;
  background: #705d4d;
  font-size: 12px;
}

.schedule-warning {
  display: block;
  margin: 6px 0;
  color: #e6a65d;
}

.description {
  margin: 4px 0 0;
  white-space: pre-wrap;
}

.delete-dialog {
  box-sizing: border-box;
  width: min(340px, calc(100% - 32px));
  padding: 20px;
  border: 1px solid #d6c2ad;
  border-radius: 8px;
  color: #2a1a0e;
  background: #fef3e2;
}

.delete-dialog::backdrop {
  background: rgb(0 0 0 / 45%);
}

.delete-dialog p {
  margin: 0 0 10px;
}

.delete-habit-name {
  font-weight: bold;
}

.delete-actions {
  display: flex;
  gap: 8px;
  margin-top: 16px;
}

.delete-actions button {
  padding: 4px 12px;
}
</style>
