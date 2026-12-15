<script setup lang="ts">
/**
 * 音频播放器：对原生 audio 的轻量封装。
 */
import { onBeforeUnmount, ref, watch } from 'vue'

const props = withDefaults(
  defineProps<{
    src: string
    autoplay?: boolean
  }>(),
  {
    autoplay: false
  }
)

const emit = defineEmits<{
  (e: 'ended'): void
  (e: 'error', message: string): void
}>()

const audioRef = ref<HTMLAudioElement | null>(null)

/** 音源变化时重新加载，并按需自动播放 */
watch(
  () => props.src,
  () => {
    const audio = audioRef.value
    if (!audio) {
      return
    }
    audio.load()
    if (props.autoplay) {
      void audio.play().catch(() => undefined)
    }
  }
)

function onEnded(): void {
  emit('ended')
}

function onError(): void {
  emit('error', '音频加载失败，请稍后重试')
}

onBeforeUnmount(() => {
  const audio = audioRef.value
  if (audio) {
    audio.pause()
  }
})
</script>

<template>
  <audio
    ref="audioRef"
    class="audio-player"
    :src="props.src"
    :autoplay="props.autoplay"
    controls
    @ended="onEnded"
    @error="onError"
  />
</template>

<style scoped>
.audio-player {
  width: 100%;
  max-width: 320px;
  height: 36px;
}
</style>
