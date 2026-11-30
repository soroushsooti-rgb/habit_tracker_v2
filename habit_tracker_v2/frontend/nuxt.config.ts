export default defineNuxtConfig({
  runtimeConfig: {
    frappeUrl: 'http://habit-tracker.localhost:8001',
    frappeInternalUrl: 'http://127.0.0.1:8001',
    oauthClientId: '',
    appUrl: 'http://localhost:3000',
  },
  app: {
    head: { title: 'پیگیری عادت‌ها', htmlAttrs: { lang: 'fa', dir: 'rtl' } },
  },
})
