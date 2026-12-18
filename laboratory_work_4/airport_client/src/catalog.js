import { PLANES, optionsOf, routeName } from './data'

export const catalog = {
  airlines: {
    title: 'Авиакомпании',
    label: (row) => row.name,
    columns: [
      ['Код', 'code'], ['Название', 'name'],
      ['Владелец аэропорта', (row) => row.is_airport_owner ? 'Да' : 'Нет'],
    ],
    fields: () => [
      { key: 'code', label: 'Код', maxlength: 3 },
      { key: 'name', label: 'Название', maxlength: 150 },
      { key: 'is_airport_owner', label: 'Владелец аэропорта', type: 'checkbox', wide: true },
    ],
  },
  'aircraft-types': {
    title: 'Типы самолётов',
    label: (row) => row.name,
    columns: [['Тип', 'name'], ['Производитель', 'manufacturer'], ['Скорость, км/ч', 'speed']],
    fields: () => [
      { key: 'name', label: 'Название', maxlength: 100 },
      { key: 'manufacturer', label: 'Производитель', maxlength: 120 },
      { key: 'speed', label: 'Скорость, км/ч', type: 'number', min: 1 },
    ],
  },
  aircraft: {
    title: 'Борта',
    label: (row) => row.registration,
    columns: [
      ['Бортовой номер', 'registration'], ['Тип', (row) => row.type_details.name],
      ['Авиакомпания', (row) => row.airline_details.name], ['Места', 'seats'],
      ['Состояние', (row) => PLANES[row.status]],
    ],
    fields: ({ types, airlines }) => [
      { key: 'registration', label: 'Бортовой номер', maxlength: 20 },
      { key: 'aircraft_type', label: 'Тип самолёта', options: types },
      { key: 'airline', label: 'Авиакомпания', options: airlines },
      { key: 'seats', label: 'Вместимость', type: 'number', min: 1 },
      { key: 'status', label: 'Состояние', options: optionsOf(PLANES), default: 'ready' },
    ],
  },
  airports: {
    title: 'Аэропорты',
    label: (row) => row.code,
    columns: [['Код', 'code'], ['Название', 'name'], ['Город', 'city']],
    fields: () => [
      { key: 'code', label: 'Код', maxlength: 3 },
      { key: 'name', label: 'Название', maxlength: 150 },
      { key: 'city', label: 'Город', maxlength: 100 },
    ],
  },
  routes: {
    title: 'Маршруты',
    label: routeName,
    columns: [
      ['Маршрут', routeName], ['Город вылета', (row) => row.origin_details.city],
      ['Город прилёта', (row) => row.destination_details.city], ['Расстояние, км', 'distance'],
    ],
    fields: ({ airports }) => [
      { key: 'origin', label: 'Пункт вылета', options: airports },
      { key: 'destination', label: 'Пункт назначения', options: airports },
      { key: 'distance', label: 'Расстояние, км', type: 'number', min: 1 },
    ],
  },
}
