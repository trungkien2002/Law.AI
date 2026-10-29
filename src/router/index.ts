import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/authStore'
import { useConversationStore } from '@/stores/conversationStore'
import { useToastStore } from '@/stores/toastStore'
import AppShell from '@/components/layout/AppShell.vue'
import ChatView from '@/views/ChatView.vue'
import LoginView from '@/views/LoginView.vue'
import NotFoundView from '@/views/NotFoundView.vue'
import RegisterView from '@/views/RegisterView.vue'
import SettingsView from '@/views/SettingsView.vue'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      component: AppShell,
      children: [
        { path: '', redirect: { name: 'chat' } },
        {
          path: 'chat/:conversationId?',
          name: 'chat',
          component: ChatView,
        },
        {
          path: 'settings',
          name: 'settings',
          component: SettingsView,
        },
      ],
    },
    { path: '/login', name: 'login', component: LoginView, meta: { guest: true } },
    { path: '/register', name: 'register', component: RegisterView, meta: { guest: true } },
    { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
  ],
  scrollBehavior() {
    return { top: 0 }
  },
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  await auth.restore()
  if (to.meta.guest && auth.isAuthenticated) return { name: 'chat' }
  await useConversationStore().ensureLoaded()
  return true
})

window.addEventListener('legalai:unauthorized', async () => {
  const auth = useAuthStore()
  if (!auth.hasSession) return
  const wasAccount = auth.isAuthenticated
  auth.clearSession()
  await auth.restore(true)
  useToastStore().info(wasAccount ? 'Phiên đăng nhập đã hết hạn. Bạn vẫn có thể trò chuyện với tư cách khách.' : 'Đã tạo lại phiên trò chuyện.')
  await useConversationStore().reload()
})
