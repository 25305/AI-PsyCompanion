<script setup lang="ts">
/**
 * 登录页：用户名 / 密码登录，成功后按 redirect 或默认跳转 /chat。
 */
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { isValidUsername, isValidPassword } from '@/utils/validate'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const form = reactive({
  username: '',
  password: ''
})

const loading = ref(false)

/** 提交登录 */
async function onSubmit(): Promise<void> {
  if (!isValidUsername(form.username)) {
    ElMessage.warning('用户名需为 3-32 位字母、数字或下划线')
    return
  }
  if (!isValidPassword(form.password)) {
    ElMessage.warning('密码长度需为 6-64 位')
    return
  }

  loading.value = true
  try {
    await authStore.login({ username: form.username.trim(), password: form.password })
    ElMessage.success('登录成功')
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/chat'
    await router.push(redirect)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '登录失败，请检查用户名或密码')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-page__card">
      <div class="auth-page__brand">
        <span class="auth-page__logo">心</span>
        <div>
          <h1 class="auth-page__title">AI 心理咨询与情感陪伴助手</h1>
          <p class="auth-page__subtitle">倾听你的情绪，陪伴每一次起伏</p>
        </div>
      </div>

      <el-form class="auth-page__form" label-position="top" @submit.prevent="onSubmit">
        <el-form-item label="用户名">
          <el-input v-model="form.username" placeholder="请输入用户名" autocomplete="username" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            placeholder="请输入密码"
            autocomplete="current-password"
            @keyup.enter="onSubmit"
          />
        </el-form-item>

        <el-button type="primary" class="auth-page__submit" :loading="loading" @click="onSubmit">
          登录
        </el-button>
      </el-form>

      <div class="auth-page__footer">
        还没有账号？<router-link to="/register">立即注册</router-link>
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
  max-width: 420px;
  padding: var(--aec-space-xl);
  background: var(--aec-card-bg);
  border-radius: var(--aec-radius-lg);
  box-shadow: var(--aec-shadow);
}

.auth-page__brand {
  display: flex;
  align-items: center;
  gap: var(--aec-space-md);
  margin-bottom: var(--aec-space-lg);
}

.auth-page__logo {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  font-size: 20px;
  font-weight: 700;
  color: #fff;
  background: var(--aec-primary);
  border-radius: var(--aec-radius);
}

.auth-page__title {
  margin: 0;
  font-size: 18px;
  color: var(--aec-text);
}

.auth-page__subtitle {
  margin: var(--aec-space-xs) 0 0;
  font-size: 12px;
  color: var(--aec-text-secondary);
}

.auth-page__form {
  margin-top: var(--aec-space-md);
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
