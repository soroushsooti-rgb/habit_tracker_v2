
<script setup lang="ts">
type Habit = {
  name: string
  habit_name: string
  description: string
  frequency: 'Daily' | 'Weekly' | 'Monthly'
  daily_time?: string | null
  weekly_target?: number | null
  monthly_target?: number | null
  is_active: number
  checked: boolean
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
}

const labels = {
  Daily: 'Daily',
  Weekly: 'Weekly',
  Monthly: 'Monthly'
}

const state = ref<State>()
const busy = ref(false)
const loading = ref(true)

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
  frequency: 'Daily' as 'Daily' | 'Weekly' | 'Monthly',
  daily_time: '08:00',
  weekly_target: 3,
  monthly_target: 10
})

const route = useRoute()

function status(cause: unknown) {
  return (cause as { statusCode?: number })?.statusCode
}

async function refresh() {
  try {
    state.value = await $fetch<State>('/api/habits')
  } catch (cause) {
    if (status(cause) !== 401) throw cause
    state.value = undefined
  }
}

onMounted(async () => {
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
    await $fetch('/api/habits', {
      method: 'POST',
      body
    })

    done?.()

    await refresh()
  }, 'تغییر ذخیره نشد. دوباره تلاش کنید.')
}

function create() {
  return change(
    {
      action: 'create',
      ...habit
    },
    () => {
      Object.assign(habit, {
        habit_name: '',
        description: '',
        frequency: 'Daily' as const,
        daily_time: '08:00',
        weekly_target: 3,
        monthly_target: 10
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

    <p
      v-if="loading"
      class="page-message"
      dir="rtl"
    >
      در حال بارگیری…
    </p>

    <section
      v-else-if="!state"
      class="auth-forms"
    >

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

        <p
          v-if="loginError"
          role="alert"
          class="panel-error"
          dir="rtl"
        >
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

      <p
        v-if="error"
        role="alert"
        class="panel-error"
        dir="rtl"
      >
        {{ error }}
      </p>

      <p
        v-if="notice"
        role="status"
        class="panel-error"
        dir="rtl"
      >
        {{ notice }}
      </p>

    </section>

    <template v-else>

      <div class="account-bar">
        <button
          :disabled="busy"
          @click="logout"
        >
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

        <select
          v-model="habit.frequency"
          aria-label="Frequency"
        >
          <option
            v-for="(label, key) in labels"
            :key="key"
            :value="key"
          >
            {{ label }}
          </option>
        </select>

        <input
          v-if="habit.frequency === 'Daily'"
          v-model="habit.daily_time"
          type="time"
          aria-label="Daily time"
          required
        >

        <input
          v-else-if="habit.frequency === 'Weekly'"
          v-model.number="habit.weekly_target"
          type="number"
          min="1"
          max="7"
          aria-label="Times per week"
          required
        >

        <input
          v-else-if="habit.frequency === 'Monthly'"
          v-model.number="habit.monthly_target"
          type="number"
          min="1"
          aria-label="Times per month"
          required
        >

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

      <!-- Habit List -->

      <section
        class="habit-list"
        aria-label="My habits"
      >

        <p
          v-if="error"
          role="alert"
          class="panel-error"
          dir="rtl"
        >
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
                  :disabled="busy || (!item.is_active && !item.checked)"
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
                  · Paused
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

            <div class="habit-progress">

              <small v-if="item.frequency === 'Daily'">
                ساعت: {{ item.daily_time || '—' }}
              </small>

              <small v-else-if="item.frequency === 'Weekly'">
                هدف هفتگی: {{ item.weekly_target }} بار
              </small>

              <small v-else>
                هدف ماهانه: {{ item.monthly_target }} بار
              </small>

              <small>
                انجام‌شده:
                {{ item.completed_count }}
                از
                {{ item.target_count }}
              </small>

              <div
                class="progress-track"
                role="progressbar"
                :aria-valuenow="item.progress"
                aria-valuemin="0"
                aria-valuemax="100"
              >
                <div
                  class="progress-fill"
                  :style="{ width: `${item.progress}%` }"
                ></div>
              </div>

              <small>
                {{ item.progress }}%
              </small>

            </div>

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

        <p
          v-if="habitToDelete"
          class="delete-habit-name"
        >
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
.habit-list {
  max-width: 900px;
  margin: 0 auto 30px;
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

button,
.login-button {
  cursor: pointer;
}

button:disabled {
  cursor: default;
}

.login-button {
  display: inline-block;
  padding: 2px 7px;
  border: 1px solid #767676;
  border-radius: 2px;
  background: #efefef;
  color: #2a1a0e;
  font: 13.33px Arial, sans-serif;
  text-decoration: none;
}

.login-button:hover {
  background: #e2e2e2;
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

.habit-list li + li {
  margin-top: 8px;
}

.habit-row label,
.description,
.delete-habit-name {
  overflow-wrap: anywhere;
}

.description {
  margin: 4px 0 0;
  white-space: pre-wrap;
}

.habit-progress {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin: 10px 0;
}

.progress-track {
  width: 160px;
  max-width: 100%;
  height: 8px;
  overflow: hidden;
  border-radius: 20px;
  background: #705d4d;
}

.progress-fill {
  height: 100%;
  border-radius: inherit;
  background: #e6a65d;
  transition: width 0.2s ease;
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
