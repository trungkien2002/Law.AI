<script setup lang="ts">
import { Eye, EyeOff } from 'lucide-vue-next'
import { ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import AuthLayout from '@/components/account/AuthLayout.vue'
import AppButton from '@/components/common/AppButton.vue'
import { useAuthStore } from '@/stores/authStore'
import { safeRedirect } from '@/utils/text'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const username = ref('')
const password = ref('')
const remember = ref(false)
const showPassword = ref(false)
const formError = ref('')

async function submit() {
  formError.value = ''
  if (!username.value.trim() || !password.value) {
    formError.value = 'Hãy nhập email hoặc tên đăng nhập và mật khẩu.'
    return
  }
  const ok = await auth.login({
    username: username.value.trim(),
    password: password.value,
    remember: remember.value,
  })
  if (ok) await router.push(safeRedirect(route.query.redirect))
}

</script>

<template>
  <AuthLayout>
    <h1 class="text-2xl font-semibold tracking-tight">Đăng nhập</h1>
    <p class="mt-2 text-sm leading-6 text-ink-muted">Đăng nhập để xem lịch sử trên nhiều thiết bị. Bạn vẫn có thể trò chuyện mà không cần tài khoản.</p>
    <form class="mt-6 space-y-4" @submit.prevent="submit">
      <div>
        <label class="mb-1.5 block text-sm font-medium" for="login-username">Email</label>
        <input id="login-username" v-model="username" class="field" type="email" autocomplete="username" placeholder="Nhập email" required />
      </div>
      <div>
        <label class="mb-1.5 block text-sm font-medium" for="login-password">Mật khẩu</label>
        <div class="relative">
          <input id="login-password" v-model="password" class="field pr-12" :type="showPassword ? 'text' : 'password'" autocomplete="current-password" placeholder="Nhập mật khẩu" required />
          <button type="button" class="absolute right-2 top-1/2 -translate-y-1/2 rounded-lg p-2 text-ink-muted" :aria-pressed="showPassword" :aria-label="showPassword ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'" @click="showPassword = !showPassword">
            <EyeOff v-if="showPassword" :size="16" aria-hidden="true" />
            <Eye v-else :size="16" aria-hidden="true" />
          </button>
        </div>
      </div>
      <label class="flex items-start gap-2 text-sm">
        <input v-model="remember" type="checkbox" class="mt-1" />
        <span>Ghi nhớ đăng nhập trên thiết bị này</span>
      </label>
        <p v-if="formError || auth.error" class="text-sm text-danger-text" role="alert">{{ formError || auth.error }}</p>
      <AppButton type="submit" block :loading="auth.loading" :disabled="auth.loading">Đăng nhập</AppButton>
    </form>
    <p class="mt-5 text-sm">
      Chưa có tài khoản?
      <RouterLink class="font-medium text-brand-text" to="/register">Đăng ký</RouterLink>
    </p>
    <RouterLink class="mt-2 inline-block text-sm text-ink-muted" to="/chat">Tiếp tục trò chuyện không đăng nhập</RouterLink>
  </AuthLayout>
</template>
