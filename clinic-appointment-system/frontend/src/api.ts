import axios, { type InternalAxiosRequestConfig } from 'axios';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000/api/v1',
  headers: { 'Content-Type': 'application/json' },
});

let accessToken: string | null = null;
let refreshToken: string | null = null;
let refreshRequest: Promise<string> | null = null;

api.interceptors.request.use((config) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
});

api.interceptors.response.use(undefined, async (error: unknown) => {
  if (!axios.isAxiosError(error) || error.response?.status !== 401 || !refreshToken) {
    return Promise.reject(error);
  }
  const config = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;
  if (!config || config._retry || config.url?.includes('/auth/refresh')) {
    return Promise.reject(error);
  }
  config._retry = true;
  try {
    if (!refreshRequest) {
      refreshRequest = axios
        .post<LoginResponse>(`${api.defaults.baseURL}/auth/refresh`, { refresh_token: refreshToken })
        .then(({ data }) => {
          accessToken = data.access_token;
          refreshToken = data.refresh_token;
          return data.access_token;
        })
        .finally(() => {
          refreshRequest = null;
        });
    }
    config.headers.Authorization = `Bearer ${await refreshRequest}`;
    return await api(config);
  } catch (refreshError) {
    accessToken = null;
    refreshToken = null;
    return Promise.reject(refreshError);
  }
});

export function setAuthTokens(access: string | null, refresh: string | null = null) {
  accessToken = access;
  refreshToken = refresh;
}

export interface User {
  id: number;
  username: string;
  email: string | null;
  phone: string | null;
  full_name: string;
  role: 'super_admin' | 'receptionist' | 'doctor' | 'patient';
  is_active: boolean;
  created_at: string;
}

export interface Doctor {
  id: number;
  full_name: string;
  username: string;
  email: string | null;
  is_active: boolean;
  specialization: string;
  consultation_fee_minor: number;
  appointment_duration_minutes: number;
  appointment_buffer_minutes: number;
  workday_start_time: string;
  workday_end_time: string;
  currency_code: string;
  phone: string | null;
  bio: string | null;
}

export interface DoctorAvailability {
  doctor_id: number;
  date: string;
  workday_start_time: string;
  workday_end_time: string;
  duration_minutes: number;
  buffer_minutes: number;
  booked_periods: Array<{ start_time: string; end_time: string }>;
}

export interface Patient {
  id: number;
  full_name: string;
  username: string;
  email: string | null;
  date_of_birth: string | null;
  phone: string | null;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface DoctorInput {
  full_name: string;
  username: string;
  email?: string;
  password: string;
  specialization: string;
  consultation_fee_minor: number;
  appointment_duration_minutes: number;
  appointment_buffer_minutes: number;
  workday_start_time: string;
  workday_end_time: string;
  currency_code: string;
  phone: string;
  bio?: string;
}

export interface PatientInput {
  full_name: string;
  username: string;
  email?: string;
  password: string;
  date_of_birth?: string;
  phone: string;
}

export interface DoctorUpdateInput {
  full_name?: string;
  specialization?: string;
  consultation_fee_minor?: number;
  appointment_duration_minutes?: number;
  appointment_buffer_minutes?: number;
  workday_start_time?: string;
  workday_end_time?: string;
  currency_code?: string;
  phone?: string;
  bio?: string | null;
  is_active?: boolean;
}

export interface PatientUpdateInput {
  full_name?: string;
  date_of_birth?: string | null;
  phone?: string;
}

export interface Appointment {
  id: number;
  doctor_id: number;
  doctor_name: string;
  patient_id: number;
  patient_name: string;
  starts_at: string;
  duration_minutes: number;
  buffer_minutes: number;
  reason: string | null;
  status: string;
  created_at: string;
}

export interface AppointmentInput {
  doctor_id: number;
  starts_at: string;
  reason?: string;
}

export interface ReceptionistInput {
  username: string;
  email?: string;
  full_name: string;
  password: string;
  phone: string;
}

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      return detail.map((item: { msg?: string }) => item.msg).filter(Boolean).join('. ');
    }
    if (!error.response) return 'Cannot reach the clinic API. Check that the backend is running.';
  }
  return 'Something went wrong. Please try again.';
}

export const authApi = {
  async login(username: string, password: string) {
    const { data } = await api.post<LoginResponse>('/auth/login', { username, password });
    return data;
  },
  async me() {
    const { data } = await api.get<User>('/auth/me');
    return data;
  },
  async completeProfile(phone: string) {
    const { data } = await api.patch<User>('/auth/me', { phone });
    return data;
  },
  async register(payload: PatientInput) {
    const { data } = await api.post<LoginResponse>('/auth/register', payload);
    return data;
  },
  async logout() {
    if (refreshToken) {
      await api.post('/auth/logout', { refresh_token: refreshToken });
    }
  },
};

export const doctorsApi = {
  async list(page = 1, pageSize = 100) {
    const { data } = await api.get<Page<Doctor>>('/doctors', {
      params: { page, page_size: pageSize },
    });
    return data;
  },
  async create(payload: DoctorInput) {
    const { data } = await api.post<Doctor>('/doctors', payload);
    return data;
  },
  async update(id: number, payload: DoctorUpdateInput) {
    const { data } = await api.patch<Doctor>(`/doctors/${id}`, payload);
    return data;
  },
  async availability(id: number, date: string) {
    const { data } = await api.get<DoctorAvailability>(`/doctors/${id}/availability`, {
      params: { date },
    });
    return data;
  },
};

export const patientsApi = {
  async list(page = 1, pageSize = 100) {
    const { data } = await api.get<Page<Patient>>('/patients', {
      params: { page, page_size: pageSize },
    });
    return data;
  },
  async create(payload: PatientInput) {
    const { data } = await api.post<Patient>('/patients', payload);
    return data;
  },
  async update(id: number, payload: PatientUpdateInput) {
    const { data } = await api.patch<Patient>(`/patients/${id}`, payload);
    return data;
  },
};

export const appointmentsApi = {
  async list() {
    const { data } = await api.get<Appointment[]>('/appointments');
    return data;
  },
  async create(payload: AppointmentInput) {
    const { data } = await api.post<Appointment>('/appointments', payload);
    return data;
  },
  async confirm(id: number) {
    const { data } = await api.post<Appointment>(`/appointments/${id}/confirm`);
    return data;
  },
  async reject(id: number) {
    const { data } = await api.post<Appointment>(`/appointments/${id}/reject`);
    return data;
  },
};

export const staffApi = {
  async listReceptionists() {
    const { data } = await api.get<User[]>('/staff/receptionists');
    return data;
  },
  async createReceptionist(payload: ReceptionistInput) {
    const { data } = await api.post<User>('/staff/receptionists', payload);
    return data;
  },
};
