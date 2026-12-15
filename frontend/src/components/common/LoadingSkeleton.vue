<script setup lang="ts">
/**
 * 骨架屏：列表加载中的占位。
 */

const props = withDefaults(
  defineProps<{
    rows?: number
    avatar?: boolean
  }>(),
  {
    rows: 4,
    avatar: false
  }
)
</script>

<template>
  <div class="loading-skeleton">
    <el-skeleton :rows="props.rows" animated>
      <template v-if="props.avatar" #template>
        <div class="loading-skeleton__item">
          <el-skeleton-item variant="circle" class="loading-skeleton__avatar" />
          <div class="loading-skeleton__content">
            <el-skeleton-item variant="h3" class="loading-skeleton__line" />
            <el-skeleton-item variant="text" class="loading-skeleton__line" />
          </div>
        </div>
      </template>
    </el-skeleton>
  </div>
</template>

<style scoped>
.loading-skeleton {
  padding: var(--aec-space-md);
  background: var(--aec-card-bg);
  border-radius: var(--aec-radius);
}

.loading-skeleton__item {
  display: flex;
  align-items: center;
  gap: var(--aec-space-md);
  margin-bottom: var(--aec-space-md);
}

.loading-skeleton__avatar {
  width: 48px;
  height: 48px;
}

.loading-skeleton__content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-sm);
}

.loading-skeleton__line {
  width: 100%;
}
</style>
