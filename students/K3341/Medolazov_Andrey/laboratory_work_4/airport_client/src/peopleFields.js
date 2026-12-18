export const employeeFields = [
  { key: 'full_name', label: 'ФИО', maxlength: 200, wide: true },
  { key: 'birth_date', label: 'Дата рождения', type: 'date' },
  { key: 'education', label: 'Образование', maxlength: 200 },
  { key: 'experience_years', label: 'Стаж, лет', type: 'number', min: 0, default: 0 },
  { key: 'passport', label: 'Паспортные данные', maxlength: 30 },
  { key: 'user', label: 'ID учётной записи', type: 'number', min: 1, required: false },
]

export const crewFields = [{ key: 'name', label: 'Название экипажа', maxlength: 100, wide: true }]
