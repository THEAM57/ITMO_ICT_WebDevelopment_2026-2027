import axios from 'axios'
import { ref } from 'vue'

export const token = ref(sessionStorage.getItem('practiceToken') || '')

export function setToken(value) {
  token.value = value
  if (value) {
    sessionStorage.setItem('practiceToken', value)
  } else {
    sessionStorage.removeItem('practiceToken')
  }
}

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8003',
  timeout: 8000,
})

api.interceptors.request.use((config) => {
  if (token.value) config.headers.Authorization = `Token ${token.value}`
  return config
})

api.interceptors.response.use(undefined, (error) => {
  if (error.response?.status === 401) setToken('')
  return Promise.reject(error)
})

export function errorMessage(error) {
  const response = error.response
  if (!response) return 'Не удалось связаться с API. Проверьте запуск Django.'
  if (response.status === 403) return 'У этой учётной записи нет прав на действие.'
  if (response.status === 404) return 'Запись не найдена.'
  if (response.data?.detail) return response.data.detail
  if (response.status === 400 && typeof response.data === 'object' && response.data) {
    return Object.values(response.data).flat().join(' ')
  }
  return `Ошибка API: HTTP ${response.status}.`
}
