<script setup lang="ts">
/**
 * 注册页：用户名 / 密码 / 确认密码 / 昵称，注册成功后跳转登录。
 */
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { register } from '@/api/auth'
import { isValidUsername, isValidPassword } from '@/utils/validate'

const router = useRouter()

const form = reactive({
  username: '',
  password: '',
  confirmPassword: '',
  nickname: ''
})

const loading = ref(false)

/** 提交注册 */
async function onSubmit(): Promise<void> {
  if (!isValidUsername(form.username)) {
    ElMessage.warning('用户名需为 3-32 位字母、数字或下划线')
    return
  }
  if (!isValidPassword(form.password)) {
    ElMessage.warning('密码长度需为 6-64 位')
    return
  }
  if (form.password !== form.confirmPassword) {
    ElMessage.warning('两次输入的密码不一致')
    return
  }

  loading.value = true
  try {
    await register({
      username: form.username.trim(),
      password: form.password,
      nickname: form.nickname.trim() || form.username.trim(),
      role: 'student'
    })
    ElMessage.success('注册成功，请登录')
    await router.push('/login')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '注册失败，请稍后重试')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-page__card">
      <div class="auth-page__header">
        <h1 class="auth-page__title">创建账号</h1>
        <p class="auth-page__subtitle">注册后即可开始记录情绪与对话陪伴</p>
      </div>

      <el-form class="auth-page__form" label-position="top" @submit.prevent="onSubmit">
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="3-32 位字母、数字或下划线" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input v-model="form.password" type="password" show-password placeholder="至少 6 位" />
        </el-form-item>
        <el-form-item label="确认密码">
          <el-input
            v-model="form.confirmPassword"
            type="password"
            show-password
            placeholder="再次输入密码"
          />
        </el-form-item>
        <el-form-item label="昵称">
          <el-input v-model="form.nickname" placeholder="希望怎么称呼你（可选）" />
        </el-form-item>

        <el-button type="primary" class="auth-page__submit" :loading="loading" @click="onSubmit">
          注册
        </el-button>
      </el-form>

      <div class="auth-page__footer">
        已有账号？<router-link to="/login">返回登录</router-link>
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  padding: var(--aec-space-lg);
  background: linear-gradient(140deg, #eef2ff 0%, var(--aec-bg) 55%, #eaf7f2 100%);
}

.auth-page__card {
  width: 100%;
  max-width: 440px;
  padding: var(--aec-space-xl);
  background: var(--aec-card-bg);
  border-radius: var(--aec-radius-lg);
  box-shadow: var(--aec-shadow);
}

.auth-page__header {
  margin-bottom: var(--aec-space-lg);
}

.auth-page__title {
  margin: 0;
  font-size: 20px;
  color: var(--aec-text);
}

.auth-page__subtitle {
  margin: var(--aec-space-xs) 0 0;
  font-size: 13px;
  color: var(--aec-text-secondary);
}

.auth-page__submit {
  width: 100%;
  margin-top: var(--aec-space-sm);
}

.auth-page__footer {
  margin-top: var(--aec-space-md);
  font-size: 13px;
  text-align: center;
  color: var(--aec-text-secondary);
}
</style>
