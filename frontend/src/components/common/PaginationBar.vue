<script setup lang="ts">
/**
 * 分页条：统一分页交互与页码事件。
 */

const props = withDefaults(
  defineProps<{
    total: number
    page: number
    pageSize: number
    pageSizes?: number[]
  }>(),
  {
    pageSizes: () => [10, 20, 50, 100]
  }
)

const emit = defineEmits<{
  (e: 'update:page', value: number): void
  (e: 'update:pageSize', value: number): void
}>()

/** 页码变化 */
function onCurrentChange(value: number): void {
  emit('update:page', value)
}

/** 每页条数变化，页码交由父组件重置为第一页 */
function onSizeChange(value: number): void {
  emit('update:pageSize', value)
}
</script>

<template>
  <el-pagination
    :current-page="props.page"
    :page-size="props.pageSize"
    :page-sizes="props.pageSizes"
    :total="props.total"
    background
    layout="total, sizes, prev, pager, next, jumper"
    @current-change="onCurrentChange"
    @size-change="onSizeChange"
  />
</template>

<style scoped>
.el-pagination {
  flex-wrap: wrap;
  gap: var(--aec-space-sm);
}
</style>
