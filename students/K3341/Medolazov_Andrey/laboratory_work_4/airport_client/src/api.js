import axios from 'axios'
import { reactive } from 'vue'

const tokenKey = 'airport-session'
export const session = reactive({ token: sessionStorage.getItem(tokenKey) || '', user: null })
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8003',
  timeout: 10000,
})

function setSession(token, user = null) {
  session.token = token
  session.user = user
  if (token) sessionStorage.setItem(tokenKey, token)
  else sessionStorage.removeItem(tokenKey)
}

api.interceptors.request.use((config) => {
  if (session.token) config.headers.Authorization = 'Token ' + session.token
  return config
})

api.interceptors.response.use(undefined, (error) => {
  const requestToken = error.config?.headers?.Authorization
  if (session.token && requestToken === 'Token ' + session.token && error.response?.status === 401) {
    setSession('')
  }
  return Promise.reject(error)
})

export async function restoreSession() {
  if (!session.token || session.user) return
  const token = session.token
  try {
    const { data } = await api.get('/auth/users/me/')
    if (session.token === token) session.user = data
  } catch (error) {
    if (session.token === token) setSession('')
  }
}

export async function logIn(credentials) {
  const { data } = await api.post('/auth/token/login/', credentials)
  setSession(data.auth_token)
  try {
    const profile = await api.get('/auth/users/me/')
    session.user = profile.data
  } catch (error) {
    setSession('')
    throw error
  }
}

export async function logOut() {
  await api.post('/auth/token/logout/')
  setSession('')
}

export function messageFor(error, fields = []) {
  const response = error.response
  if (!response) return 'Не удалось связаться с сервером. Проверьте запуск Django.'
  const { status, data } = response
  if (status === 401) return 'Войдите снова, чтобы продолжить.'
  if (status === 403) return 'У вашей учётной записи нет прав на это действие.'
  if (status === 404) return 'Запись не найдена.'
  if (typeof data?.detail === 'string') return data.detail
  if (status === 400 && data && typeof data === 'object') {
    return Object.entries(data).map(([field, messages]) => {
      const fieldLabel = fields.find((item) => item.key === field)?.label
      return (fieldLabel ? fieldLabel + ' — ' : '') + (Array.isArray(messages) ? messages.join(' ') : messages)
    }).join(' ')
  }
  return 'Ошибка сервера, HTTP ' + status + '.'
}

export function resourcePath(resource, id) {
  return '/api/' + resource + '/' + (id == null ? '' : id + '/')
}

export async function allOptions(resource, label) {
  const options = []
  let page = 1
  let next
  do {
    const { data } = await api.get(resourcePath(resource), { params: { page } })
    options.push(...data.results.map((item) => ({ value: item.id, label: label(item) })))
    next = data.next
    page++
  } while (next)
  return options
}
