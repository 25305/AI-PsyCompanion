<script setup lang="ts">
/**
 * 空状态占位：支持自定义描述、图片与操作区。
 */

const props = withDefaults(
  defineProps<{
    description?: string
    image?: string
  }>(),
  {
    description: '暂无数据',
    image: ''
  }
)
</script>

<template>
  <div class="empty-state">
    <el-empty :description="props.description" :image="props.image || undefined">
      <template v-if="$slots.actions" #default>
        <div class="empty-state__actions">
          <slot name="actions" />
        </div>
      </template>
    </el-empty>
  </div>
</template>

<style scoped>
.empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--aec-space-lg) 0;
}

.empty-state__actions {
  display: flex;
  gap: var(--aec-space-sm);
  justify-content: center;
}
</style>
