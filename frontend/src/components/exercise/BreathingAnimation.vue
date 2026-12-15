<script setup lang="ts">
/**
 * 呼吸动画：通过圆圈缩放引导吸气 / 屏息 / 呼气 / 放松。
 */
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    running: boolean
    phase: 'inhale' | 'hold' | 'exhale' | 'rest'
  }>(),
  {
    running: false
  }
)

/** 阶段文案 */
const PHASE_TEXT: Record<string, string> = {
  inhale: '吸气',
  hold: '屏息',
  exhale: '呼气',
  rest: '放松'
}

const phaseText = computed(() => PHASE_TEXT[props.phase] || '放松')

/** 圆圈尺寸与动画节奏 */
const circleStyle = computed(() => {
  const scaleMap: Record<string, number> = {
    inhale: 1.28,
    hold: 1.28,
    exhale: 0.82,
    rest: 1
  }
  const durationMap: Record<string, number> = {
    inhale: 4,
    hold: 0.6,
    exhale: 8,
    rest: 1.2
  }
  return {
    transform: `scale(${props.running ? scaleMap[props.phase] : 1})`,
    transitionDuration: `${props.running ? durationMap[props.phase] : 0.4}s`
  }
})
</script>

<template>
  <div class="breathing-animation">
    <div class="breathing-animation__ring" />
    <div class="breathing-animation__circle" :class="`is-${props.phase}`" :style="circleStyle">
      <span class="breathing-animation__text">{{ props.running ? phaseText : '准备开始' }}</span>
    </div>
  </div>
</template>

<style scoped>
.breathing-animation {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 240px;
  height: 240px;
}

.breathing-animation__ring {
  position: absolute;
  inset: 0;
  border: 1px dashed var(--aec-primary-light);
  border-radius: 50%;
  opacity: 0.6;
}

.breathing-animation__circle {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 160px;
  height: 160px;
  background: radial-gradient(circle at 30% 25%, var(--aec-primary-light), var(--aec-primary));
  border-radius: 50%;
  box-shadow: 0 10px 30px rgba(107, 138, 253, 0.35);
  transition-property: transform;
  transition-timing-function: ease-in-out;
}

.breathing-animation__circle.is-hold {
  box-shadow: 0 6px 18px rgba(107, 138, 253, 0.25);
}

.breathing-animation__circle.is-rest {
  background: radial-gradient(circle at 30% 25%, #b9e5d6, var(--aec-success));
}

.breathing-animation__text {
  font-size: 16px;
  font-weight: 600;
  color: #fff;
  letter-spacing: 2px;
}
</style>
