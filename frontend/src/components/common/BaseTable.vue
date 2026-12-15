<script setup lang="ts" generic="T">
/**
 * 通用表格：封装列配置、加载态、多选与分页。
 * 通过 columns 的 slot 字段可自定义列渲染。
 */
import PaginationBar from './PaginationBar.vue'

interface BaseTableColumn {
  /** 字段名 */
  prop?: string
  /** 列标题 */
  label: string
  width?: number | string
  minWidth?: number | string
  align?: 'left' | 'center' | 'right'
  /** 具名插槽名，配置后使用插槽渲染该列 */
  slot?: string
  showOverflowTooltip?: boolean
}

const props = withDefaults(
  defineProps<{
    columns: BaseTableColumn[]
    data: T[]
    loading?: boolean
    total?: number
    page?: number
    pageSize?: number
    rowKey?: string
    /** 是否显示多选列 */
    selection?: boolean
  }>(),
  {
    loading: false,
    total: 0,
    page: 1,
    pageSize: 10,
    rowKey: 'id',
    selection: false
  }
)

const emit = defineEmits<{
  (e: 'update:page', value: number): void
  (e: 'update:pageSize', value: number): void
  (e: 'selection-change', rows: T[]): void
}>()

/** 表格多选变化 */
function onSelectionChange(rows: T[]): void {
  emit('selection-change', rows)
}

/** 页码变化 */
function onPageChange(value: number): void {
  emit('update:page', value)
}

/** 每页条数变化 */
function onPageSizeChange(value: number): void {
  emit('update:pageSize', value)
}
</script>

<template>
  <div class="base-table">
    <el-table
      v-loading="props.loading"
      :data="props.data"
      :row-key="props.rowKey"
      border
      stripe
      @selection-change="onSelectionChange"
    >
      <el-table-column v-if="props.selection" type="selection" width="48" />
      <el-table-column
        v-for="column in props.columns"
        :key="column.label"
        :prop="column.prop"
        :label="column.label"
        :width="column.width"
        :min-width="column.minWidth"
        :align="column.align || 'left'"
        :show-overflow-tooltip="column.showOverflowTooltip"
      >
        <template v-if="column.slot" #default="scope">
          <slot :name="column.slot" :row="scope.row as T" :index="scope.$index" />
        </template>
      </el-table-column>
    </el-table>

    <div v-if="props.total > 0" class="base-table__pager">
      <PaginationBar
        :total="props.total"
        :page="props.page"
        :page-size="props.pageSize"
        @update:page="onPageChange"
        @update:page-size="onPageSizeChange"
      />
    </div>
  </div>
</template>

<style scoped>
.base-table {
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-md);
}

.base-table__pager {
  display: flex;
  justify-content: flex-end;
}
</style>
