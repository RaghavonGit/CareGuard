import axios from 'axios'

const client = axios.create({ baseURL: '/api' })

export const predictPatient  = (data)           => client.post('/predict', data)
export const fetchPatients   = ()                => client.get('/patients')
export const createPatient   = (data)            => client.post('/patients', data)
export const saveOutcome     = (id, outcome)     => client.post(`/patients/${id}/outcome`, { outcome })
