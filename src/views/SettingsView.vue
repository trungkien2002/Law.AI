<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AppButton from '@/components/common/AppButton.vue'
import { useSpeechSynthesis } from '@/composables/useSpeechSynthesis'
import { isApiError } from '@/services/apiError'
import { useAuthStore } from '@/stores/authStore'
import { useSettingsStore } from '@/stores/settingsStore'
import { useThemeStore, type ThemeMode } from '@/stores/themeStore'
import { useToastStore } from '@/stores/toastStore'
import { useUiStore } from '@/stores/uiStore'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const settings = useSettingsStore()
const theme = useThemeStore()
const toast = useToastStore()
const ui = useUiStore()
const { supported, voices, stop } = useSpeechSynthesis()

const themeReady = ref(false)
const currentPassword = ref('')
const nextPassword = ref('')
const passwordBusy = ref(false)
const passwordNotice = ref('')

async function updatePassword() {
  passwordNotice.value = ''
  if (nextPassword.value.length < 15 || nextPassword.value.length > 128) {
    passwordNotice.value = 'Mật khẩu mới cần từ 15 đến 128 ký tự.'
    return
  }
  passwordBusy.value = true
  try {
    await auth.changePassword(currentPassword.value, nextPassword.value)
    currentPassword.value = ''
    nextPassword.value = ''
    passwordNotice.value = 'Đã đổi mật khẩu và đăng xuất các phiên khác.'
  } catch (error) {
    passwordNotice.value = isApiError(error) ? error.message : 'Không đổi được mật khẩu.'
  } finally {
    passwordBusy.value = false
  }
}

const orderedVoices = computed(() => [...voices.value].sort((a, b) => {
  const av = a.lang.toLowerCase().startsWith('vi') ? 0 : 1
  const bv = b.lang.toLowerCase().startsWith('vi') ? 0 : 1
  return av - bv || a.name.localeCompare(b.name, 'vi')
}))

const themes: Array<{ id: ThemeMode, label: string }> = [
  { id: 'light', label: 'Sáng' },
  { id: 'dark', label: 'Tối' },
  { id: 'system', label: 'Theo hệ thống' },
]

function onSpeechEnabled(checked: boolean) {
  settings.setSpeechEnabled(checked)
  if (!checked) stop()
}

function onAutoRead(checked: boolean) {
  settings.setAutoReadAnswers(checked)
  if (!checked) stop()
}

function scrollToHash() {
  if (!route.hash || !/^#[A-Za-z][\w-]*$/.test(route.hash)) return
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  document.getElementById(route.hash.slice(1))?.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' })
}

onMounted(() => {
  ui.setPageTitle('Cài đặt')
  void nextTick(() => {
    scrollToHash()
    requestAnimationFrame(() => {
      themeReady.value = true
    })
  })
})

function chooseTheme(id: ThemeMode) {
  if (!themeReady.value) return
  theme.setMode(id)
}

watch(() => route.hash, () => void nextTick(scrollToHash))
async function logout() {
  const confirmed = await auth.logout()
  if (confirmed) toast.success('Đã đăng xuất.')
  else toast.error('Đã xóa phiên trên thiết bị này, nhưng máy chủ chưa xác nhận đăng xuất.')
  await router.push('/chat')
}

</script>

<template>
  <div class="h-full overflow-y-auto">
    <div class="mx-auto flex w-full max-w-3xl flex-col gap-4 px-4 py-6">
      <h2 class="text-2xl font-semibold">Cài đặt</h2>

      <section id="account" class="rounded-2xl border border-line bg-surface p-4">
        <h3 class="font-semibold">Tài khoản</h3>
        <div v-if="auth.user" class="mt-3 text-sm leading-6">
          <p>{{ auth.user.name }}</p>
          <p class="text-ink-muted">{{ auth.user.email }}</p>
          <p class="mt-2 text-ink-muted">Hội thoại được lưu riêng theo tài khoản trên máy chủ.</p>
          <AppButton class="mt-3" variant="secondary" @click="logout">Đăng xuất</AppButton>
          <form class="mt-4 space-y-3" @submit.prevent="updatePassword">
            <label class="block" for="current-password">Mật khẩu hiện tại</label>
            <input id="current-password" v-model="currentPassword" class="field" type="password" autocomplete="current-password" maxlength="128" required />
            <label class="block" for="new-password">Mật khẩu mới</label>
            <input id="new-password" v-model="nextPassword" class="field" type="password" autocomplete="new-password" minlength="15" maxlength="128" required />
            <AppButton type="submit" variant="secondary" :loading="passwordBusy">Đổi mật khẩu</AppButton>
            <p v-if="passwordNotice" role="status">{{ passwordNotice }}</p>
          </form>
        </div>
        <div v-else class="mt-3 text-sm leading-6 text-ink-muted">
          <p>Bạn có thể hỏi ngay mà không cần đăng nhập. Lịch sử khách được lưu trên máy chủ và mở lại bằng trình duyệt này. Đăng nhập để xem lịch sử trên nhiều thiết bị.</p>
          <div class="mt-3 flex flex-wrap gap-2">
            <RouterLink class="inline-flex h-10 items-center rounded-xl bg-brand px-4 text-sm font-medium text-on-brand" to="/login">Đăng nhập</RouterLink>
            <RouterLink class="inline-flex h-10 items-center rounded-xl border border-line px-4 text-sm font-medium" to="/register">Đăng ký</RouterLink>
          </div>
        </div>
      </section>

      <section id="appearance" class="rounded-2xl border border-line bg-surface p-4">
        <h3 class="font-semibold">Giao diện</h3>
        <div class="mt-3 flex flex-wrap gap-3 text-sm">
          <label v-for="item in themes" :key="item.id" class="inline-flex items-center gap-2">
            <input type="radio" name="theme" :value="item.id" :checked="theme.mode === item.id" @change="chooseTheme(item.id)" />
            {{ item.label }}
          </label>
        </div>
      </section>

      <section id="voice" class="rounded-2xl border border-line bg-surface p-4">
        <h3 class="font-semibold">Giọng nói</h3>
        <div v-if="!supported" class="mt-3 text-sm text-ink-muted">Trình duyệt này không hỗ trợ đọc văn bản.</div>
        <div v-else class="mt-3 space-y-4 text-sm">
          <label class="flex items-start gap-2">
            <input :checked="settings.speechEnabled" type="checkbox" class="mt-1" @change="onSpeechEnabled(($event.target as HTMLInputElement).checked)" />
            <span>Hiện nút nghe trên từng câu trả lời.</span>
          </label>
          <label class="flex items-start gap-2">
            <input :checked="settings.autoReadAnswers" type="checkbox" class="mt-1" @change="onAutoRead(($event.target as HTMLInputElement).checked)" />
            <span>Tự đọc câu trả lời khi có kết quả, để nghe mà không cần đọc chữ. Bật xong, câu trả lời vừa xong sẽ được đọc ngay.</span>
          </label>
          <div>
            <label class="mb-1.5 block font-medium" for="voice-select">Giọng đọc</label>
            <select id="voice-select" class="field" :value="settings.speechVoiceURI ?? ''" @change="settings.setSpeechVoiceURI(($event.target as HTMLSelectElement).value || null)">
              <option value="">Tự động, ưu tiên tiếng Việt</option>
              <option v-for="voice in orderedVoices" :key="voice.voiceURI" :value="voice.voiceURI">{{ voice.name }} · {{ voice.lang }}</option>
            </select>
            <p v-if="!orderedVoices.length" class="mt-2 text-ink-muted">Trình duyệt chưa cung cấp danh sách giọng đọc.</p>
          </div>
          <div>
            <label class="mb-1.5 block font-medium" for="voice-rate">Tốc độ đọc: {{ settings.speechRate.toFixed(1) }}×</label>
            <input id="voice-rate" :value="settings.speechRate" type="range" min="0.8" max="1.2" step="0.1" @input="settings.setSpeechRate(Number(($event.target as HTMLInputElement).value))" />
          </div>
        </div>
        <label class="mt-4 flex items-start gap-2 text-sm">
          <input :checked="settings.autoSendVoice" type="checkbox" class="mt-1" @change="settings.setAutoSendVoice(($event.target as HTMLInputElement).checked)" />
          <span>Tự động gửi sau khi trình duyệt kết thúc nhận dạng. Mặc định tắt. Bấm dừng để giữ nội dung và sửa trước khi gửi.</span>
        </label>
      </section>

      <section id="history" class="rounded-2xl border border-line bg-surface p-4">
        <h3 class="font-semibold">Lưu lịch sử</h3>
        <p class="mt-2 text-sm leading-6 text-ink-muted">Câu hỏi và câu trả lời tự động được lưu. Nếu đăng nhập hoặc tạo tài khoản, các cuộc chat khách hiện có sẽ chuyển vào tài khoản của bạn.</p>
      </section>
    </div>

  </div>
</template>
