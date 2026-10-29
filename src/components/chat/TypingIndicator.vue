<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { Clock, LoaderCircle } from 'lucide-vue-next'
import type { ChatMessage } from '@/types/chat'
import { formatElapsed } from '@/utils/elapsed'

const props = defineProps<{ message: ChatMessage }>()
const tick = ref(Date.now())
const observedAt = ref(Date.now())
const baseline = ref(0)
let timer = 0
watch(() => props.message.processing, (progress) => {
  observedAt.value = Date.now()
  baseline.value = progress?.elapsed_seconds ?? Math.max(0, (Date.now() - Date.parse(props.message.createdAt)) / 1000)
  tick.value = observedAt.value
}, { immediate: true })
const elapsed = computed(() => baseline.value + Math.max(0, tick.value - observedAt.value) / 1000)
const phase = computed(() => props.message.processing?.phase)
const ahead = computed(() => props.message.processing?.queue_position ?? 0)
const label = computed(() => phase.value === 'generating' ? 'AI đang xử lý câu hỏi và soạn câu trả lời' : phase.value === 'queued' && ahead.value > 0 ? 'Câu hỏi đang chờ đến lượt' : 'Đang chuẩn bị câu trả lời')
onMounted(() => { timer = window.setInterval(() => { tick.value = Date.now() }, 1000) })
onUnmounted(() => window.clearInterval(timer))
</script>

<template>
  <div class="space-y-3 py-1 text-sm text-ink-muted" aria-busy="true">
    <div class="flex items-center gap-2.5" role="status">
      <LoaderCircle :size="18" class="shrink-0 animate-spin text-brand motion-reduce:animate-none" aria-hidden="true" />
      <span>{{ label }}</span>
    </div>
    <div class="flex flex-wrap items-center gap-x-4 gap-y-1 pl-7 text-xs">
      <span class="inline-flex items-center gap-1.5" aria-live="off">
        <Clock :size="14" aria-hidden="true" />
        Đã chờ <span class="tabular-nums">{{ formatElapsed(elapsed) }}</span>
      </span>
      <span v-if="phase === 'queued' && ahead > 0">Có {{ ahead }} câu hỏi trước bạn</span>
    </div>
    <p v-if="elapsed >= 30" class="pl-7 text-xs leading-5">Câu trả lời vẫn đang được xử lý. Bạn có thể quay lại hội thoại này để xem kết quả đã lưu.</p>
  </div>
</template>
