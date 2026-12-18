import { ref } from 'vue'
import { api, messageFor, resourcePath } from './api'

export const STATUS = { planned: 'Запланирован', departed: 'Вылетел', completed: 'Завершён', cancelled: 'Отменён' }
export const PLANES = { ready: 'Исправен', maintenance: 'В ремонте' }
export const ROLES = { captain: 'Командир', copilot: 'Второй пилот', navigator: 'Штурман', attendant: 'Бортпроводник' }
export const optionsOf = (labels) => Object.entries(labels).map(([value, label]) => ({ value, label }))
export const routeName = (item) => item.origin_details.code + ' → ' + item.destination_details.code
export const airportName = (item) => item.code + ' · ' + item.city
export const planeName = (item) => item.registration + ' · ' + item.type_details.name

const timeOptions = { timeZone: 'Europe/Moscow', hourCycle: 'h23' }
const dayTime = new Intl.DateTimeFormat('ru-RU', { ...timeOptions, dateStyle: 'medium', timeStyle: 'short' })
const scheduleDay = new Intl.DateTimeFormat('ru-RU', { ...timeOptions, day: 'numeric', month: 'short', year: 'numeric' })
const scheduleTime = new Intl.DateTimeFormat('ru-RU', { ...timeOptions, hour: '2-digit', minute: '2-digit' })
const formTime = new Intl.DateTimeFormat('sv-SE', {
  ...timeOptions, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit',
})
const calendar = new Intl.DateTimeFormat('ru-RU', { dateStyle: 'medium', timeZone: 'UTC' })
export const dateTime = (value) => value ? dayTime.format(new Date(value)) : '—'
export const departureDay = (value) => scheduleDay.format(new Date(value))
export const departureTime = (value) => scheduleTime.format(new Date(value))
export const dateLabel = (value) => value ? calendar.format(new Date(value)) : '—'
export const toFormTime = (value) => value ? formTime.format(new Date(value)).replace(' ', 'T') : ''
export const toApiTime = (value) => value + '+03:00'
export const today = () => toFormTime(new Date()).slice(0, 10)

export function usePage(resource) {
  const data = ref({ results: [], count: 0 })
  const page = ref(1)
  const pending = ref(true)
  const problem = ref('')
  let revision = 0

  async function load(params = {}, target = page.value) {
    const current = ++revision
    pending.value = true
    problem.value = ''
    try {
      const query = Object.fromEntries(Object.entries(params).filter(([, value]) => value !== '' && value != null))
      const response = await api.get(resourcePath(resource), { params: { ...query, page: target } })
      if (current === revision) {
        data.value = response.data
        page.value = target
      }
    } catch (error) {
      if (current === revision) problem.value = messageFor(error)
    } finally {
      if (current === revision) pending.value = false
    }
  }

  return { data, page, pending, problem, load }
}

export function useItem(resource, id) {
  const item = ref(null)
  const problem = ref('')
  async function reload() {
    try {
      const { data } = await api.get(resourcePath(resource, id))
      item.value = data
      problem.value = ''
    } catch (error) {
      problem.value = messageFor(error)
    }
  }
  return { item, problem, reload }
}
