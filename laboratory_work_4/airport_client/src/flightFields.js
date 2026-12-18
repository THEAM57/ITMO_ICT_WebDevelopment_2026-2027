import { allOptions } from './api'
import { planeName, routeName, toApiTime, toFormTime } from './data'

export async function flightChoices() {
  const [routes, aircraft, crews] = await Promise.all([
    allOptions('routes', routeName), allOptions('aircraft', planeName), allOptions('crews', (item) => item.name),
  ])
  return { routes, aircraft, crews }
}

export function flightFields({ routes, aircraft, crews }) {
  return [
    { key: 'number', label: 'Номер рейса', maxlength: 20 },
    { key: 'route', label: 'Маршрут', options: routes },
    { key: 'aircraft', label: 'Борт', options: aircraft },
    { key: 'crew', label: 'Экипаж', options: crews },
    { key: 'departure', label: 'Вылет, МСК', type: 'datetime-local', step: 1 },
    { key: 'arrival', label: 'Прилёт, МСК', type: 'datetime-local', step: 1 },
    { key: 'tickets_sold', label: 'Продано билетов', type: 'number', min: 0, default: 0 },
  ]
}

export function flightInitial(record) {
  return { ...record, departure: toFormTime(record.departure), arrival: toFormTime(record.arrival) }
}

export function flightPayload(values) {
  return { ...values, departure: toApiTime(values.departure), arrival: toApiTime(values.arrival) }
}
