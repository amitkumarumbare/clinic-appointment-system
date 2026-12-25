import { useMemo, useState } from 'react';
import {
  Alert,
  Avatar,
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  Drawer,
  IconButton,
  InputAdornment,
  MenuItem,
  Paper,
  Stack,
  Switch,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Toolbar,
  Tooltip,
  Typography,
} from '@mui/material';
import AddRoundedIcon from '@mui/icons-material/AddRounded';
import ArrowForwardRoundedIcon from '@mui/icons-material/ArrowForwardRounded';
import DashboardRoundedIcon from '@mui/icons-material/DashboardRounded';
import EventAvailableRoundedIcon from '@mui/icons-material/EventAvailableRounded';
import LocalHospitalRoundedIcon from '@mui/icons-material/LocalHospitalRounded';
import LogoutRoundedIcon from '@mui/icons-material/LogoutRounded';
import ManageAccountsRoundedIcon from '@mui/icons-material/ManageAccountsRounded';
import MenuRoundedIcon from '@mui/icons-material/MenuRounded';
import PeopleAltRoundedIcon from '@mui/icons-material/PeopleAltRounded';
import SearchRoundedIcon from '@mui/icons-material/SearchRounded';
import ShieldRoundedIcon from '@mui/icons-material/ShieldRounded';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  authApi,
  doctorsApi,
  getErrorMessage,
  patientsApi,
  setAuthTokens,
  type Doctor,
  type DoctorInput,
  appointmentsApi,
  staffApi,
  type Appointment,
  type Patient,
  type PatientInput,
  type ReceptionistInput,
  type DoctorAvailability,
  type User,
} from './api';

type PageName = 'overview' | 'doctors' | 'patients' | 'appointments' | 'staff';
type Session = { user: User; accessToken: string };
const staffRoles = ['super_admin', 'receptionist'];

function initials(name: string) {
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join('')
    .toUpperCase();
}

function formatFee(amount: number, currency: string) {
  return new Intl.NumberFormat(undefined, { style: 'currency', currency }).format(amount / 100);
}

function LoginPage({ onLogin }: { onLogin: (session: Session) => void }) {
  const [isRegistering, setIsRegistering] = useState(false);
  const [fullName, setFullName] = useState('');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [phone, setPhone] = useState('');
  const mutation = useMutation({
    mutationFn: async () => {
      const tokens = isRegistering
        ? await authApi.register({
          username,
          email: email.trim() || undefined,
          full_name: fullName,
          password,
          phone,
        })
        : await authApi.login(username, password);
      setAuthTokens(tokens.access_token, tokens.refresh_token);
      try {
        const user = await authApi.me();
        return { user, accessToken: tokens.access_token };
      } catch (error) {
        setAuthTokens(null);
        throw error;
      }
    },
    onSuccess: onLogin,
  });

  return (
    <Box className="login-page">
      <Box className="login-art" aria-hidden="true">
        <div className="art-glow art-glow-one" />
        <div className="art-glow art-glow-two" />
        <Box className="art-copy">
          <Avatar className="brand-mark brand-mark-large"><LocalHospitalRoundedIcon /></Avatar>
          <Typography className="eyebrow light-eyebrow">CARE, CONNECTED</Typography>
          <Typography variant="h2" className="art-title">
            Better care starts with a clearer picture.
          </Typography>
          <Typography className="art-description">
            Your clinic’s calm, connected workspace for the people who make every visit matter.
          </Typography>
          <Box className="art-note">
            <ShieldRoundedIcon />
            <Typography variant="body2">Private by design. Built for your care team.</Typography>
          </Box>
        </Box>
        <Typography className="art-footer">CLINIC WORKSPACE <span>·</span> SECURE ACCESS</Typography>
      </Box>

      <Box className="login-panel">
        <Box className="login-panel-top">
          <Avatar className="brand-mark"><LocalHospitalRoundedIcon /></Avatar>
          <Typography className="brand-wordmark">care<span>desk</span></Typography>
        </Box>
        <Box className="login-form-wrap">
          <Typography className="eyebrow">{isRegistering ? 'NEW PATIENT' : 'WELCOME BACK'}</Typography>
          <Typography variant="h4" className="login-title">
            {isRegistering ? 'Create your patient account' : 'Sign in to your clinic'}
          </Typography>
          <Typography color="text.secondary" sx={{ mb: 3.5 }}>
            {isRegistering ? 'Create an account to book and manage appointments.' : 'Use your clinic account to continue.'}
          </Typography>
          {mutation.isError && (
            <Alert severity="error" sx={{ mb: 2 }}>{getErrorMessage(mutation.error)}</Alert>
          )}
          <Box
            component="form"
            onSubmit={(event) => {
              event.preventDefault();
              mutation.mutate();
            }}
          >
            <Stack spacing={2.25}>
              {isRegistering && (
                <TextField
                  label="Full name"
                  autoComplete="name"
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  required
                  fullWidth
                />
              )}
              <TextField
                label="Username"
                autoComplete="username"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
                inputProps={{
                  minLength: 3,
                  maxLength: 64,
                  pattern: isRegistering ? '[A-Za-z0-9][A-Za-z0-9._-]*' : undefined,
                }}
                helperText={isRegistering ? 'Use 3-64 letters, numbers, dots, underscores, or hyphens.' : 'Existing accounts may also sign in with their previous email.'}
                required
                fullWidth
              />
              {isRegistering && (
                <TextField
                  label="Mobile number"
                  type="tel"
                  autoComplete="tel"
                  value={phone}
                  onChange={(event) => setPhone(event.target.value)}
                  required
                  fullWidth
                />
              )}
              {isRegistering && (
                <TextField
                  label="Email address (optional)"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  fullWidth
                />
              )}
              <TextField
                label="Password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                inputProps={{ minLength: isRegistering ? 12 : 1, maxLength: 128 }}
                helperText={isRegistering ? 'Use at least 12 characters.' : undefined}
                required
                fullWidth
              />
              <Button
                type="submit"
                variant="contained"
                size="large"
                disabled={mutation.isPending || username.trim().length < 3 || (isRegistering && (password.length < 12 || !phone.trim()))}
                endIcon={mutation.isPending ? <CircularProgress size={18} color="inherit" /> : <ArrowForwardRoundedIcon />}
                sx={{ mt: 1, minHeight: 52 }}
              >
                {mutation.isPending ? 'Please wait…' : isRegistering ? 'Create account' : 'Sign in'}
              </Button>
            </Stack>
          </Box>
          <Button
            className="login-help"
            color="inherit"
            onClick={() => {
              setIsRegistering(!isRegistering);
              mutation.reset();
            }}
          >
            {isRegistering ? 'Already have an account? Sign in' : 'New patient? Create an account'}
          </Button>
        </Box>
        <Typography className="login-legal">© 2026 Caredesk Clinic Workspace</Typography>
      </Box>
    </Box>
  );
}

function Sidebar({
  page,
  onNavigate,
  user,
  onLogout,
  mobile = false,
  onClose,
}: {
  page: PageName;
  onNavigate: (page: PageName) => void;
  user: User;
  onLogout: () => void;
  mobile?: boolean;
  onClose?: () => void;
}) {
  const staff = staffRoles.includes(user.role);
  const navigation = [
    { key: 'overview' as const, label: 'Overview', icon: <DashboardRoundedIcon /> },
    { key: 'doctors' as const, label: 'Doctors', icon: <LocalHospitalRoundedIcon /> },
    { key: 'appointments' as const, label: 'Appointments', icon: <EventAvailableRoundedIcon /> },
    ...(staff ? [{ key: 'patients' as const, label: 'Patients', icon: <PeopleAltRoundedIcon /> }] : []),
    ...(user.role === 'super_admin' ? [{ key: 'staff' as const, label: 'Staff', icon: <ManageAccountsRoundedIcon /> }] : []),
  ];

  return (
    <Box className={`sidebar${mobile ? ' sidebar-mobile' : ''}`}>
      <Box className="sidebar-brand">
        <Avatar className="brand-mark"><LocalHospitalRoundedIcon /></Avatar>
        <Typography className="brand-wordmark">care<span>desk</span></Typography>
      </Box>
      <Typography className="nav-caption">WORKSPACE</Typography>
      <Stack spacing={0.65} className="nav-list">
        {navigation.map((item) => (
          <Button
            key={item.key}
            className={`nav-item${page === item.key ? ' nav-item-active' : ''}`}
            startIcon={item.icon}
            onClick={() => {
              onNavigate(item.key);
              onClose?.();
            }}
          >
            {item.label}
            {page === item.key && <span className="nav-active-dot" />}
          </Button>
        ))}
      </Stack>
      <Box className="sidebar-bottom">
        <Paper className="care-card" elevation={0}>
          <Box className="care-card-icon"><ShieldRoundedIcon /></Box>
          <Typography variant="subtitle2" fontWeight={700}>Care, kept connected</Typography>
          <Typography variant="caption" color="text.secondary">
            Your team and your patients, all in one place.
          </Typography>
        </Paper>
        <Divider sx={{ my: 2.2 }} />
        <Box className="sidebar-user">
          <Avatar className="user-avatar">{initials(user.full_name)}</Avatar>
          <Box sx={{ minWidth: 0, flex: 1 }}>
            <Typography variant="body2" fontWeight={700} noWrap>{user.full_name}</Typography>
            <Typography variant="caption" color="text.secondary" className="role-label">
              {user.role.replace('_', ' ')}
            </Typography>
          </Box>
          <Tooltip title="Sign out">
            <IconButton size="small" onClick={onLogout} aria-label="Sign out">
              <LogoutRoundedIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Box>
      </Box>
    </Box>
  );
}

function PageHeading({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow: string;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <Box className="page-heading">
      <Box>
        <Typography className="eyebrow">{eyebrow}</Typography>
        <Typography variant="h4" className="page-title">{title}</Typography>
        <Typography color="text.secondary" className="page-description">{description}</Typography>
      </Box>
      {action}
    </Box>
  );
}

function StatCard({
  label,
  value,
  note,
  icon,
  tint,
}: {
  label: string;
  value: number | string;
  note: string;
  icon: React.ReactNode;
  tint: 'blue' | 'mint' | 'peach';
}) {
  return (
    <Paper className="stat-card" elevation={0}>
      <Box className="stat-card-top">
        <Typography variant="body2" color="text.secondary">{label}</Typography>
        <Avatar className={`stat-icon stat-icon-${tint}`}>{icon}</Avatar>
      </Box>
      <Typography variant="h3" className="stat-value">{value}</Typography>
      <Typography variant="caption" color="text.secondary">{note}</Typography>
    </Paper>
  );
}

function Overview({ user, onNavigate }: { user: User; onNavigate: (page: PageName) => void }) {
  const staff = staffRoles.includes(user.role);
  const doctors = useQuery({ queryKey: ['doctors'], queryFn: () => doctorsApi.list() });
  const appointments = useQuery({ queryKey: ['appointments'], queryFn: () => appointmentsApi.list() });
  const patients = useQuery({
    queryKey: ['patients'],
    queryFn: () => patientsApi.list(),
    enabled: staff,
  });
  const loading = doctors.isLoading || appointments.isLoading || (staff && patients.isLoading);
  const error = doctors.error || appointments.error || patients.error;

  return (
    <>
      <PageHeading
        eyebrow="YOUR CLINIC AT A GLANCE"
        title={`Good ${new Date().getHours() < 12 ? 'morning' : new Date().getHours() < 17 ? 'afternoon' : 'evening'}, ${user.full_name.split(' ')[0]}`}
        description="Here’s what’s happening across your clinic today."
      />
      {error && <Alert severity="error" sx={{ mb: 2 }}>{getErrorMessage(error)}</Alert>}
      <Box className="stats-grid">
        <StatCard label="Doctors" value={loading ? '—' : doctors.data?.total ?? 0} note="In your care team" icon={<LocalHospitalRoundedIcon />} tint="blue" />
        {staff && <StatCard label="Patients" value={loading ? '—' : patients.data?.total ?? 0} note="Registered in the clinic" icon={<PeopleAltRoundedIcon />} tint="mint" />}
        <StatCard label="Appointments" value={loading ? '—' : appointments.data?.length ?? 0} note="In your appointment list" icon={<EventAvailableRoundedIcon />} tint="peach" />
      </Box>

      {user.role === 'doctor' && (
        <Paper className="directory-panel" elevation={0} sx={{ mt: 2.5 }}>
          <Box className="directory-toolbar">
            <Box>
              <Typography variant="subtitle1" fontWeight={750}>Your appointments</Typography>
              <Typography variant="body2" color="text.secondary">
                All appointments assigned to you.
              </Typography>
            </Box>
            <Button variant="text" onClick={() => onNavigate('appointments')}>Open appointments</Button>
          </Box>
          {appointments.isLoading ? <LoadingState /> : appointments.error ? null : !appointments.data?.length ? (
            <EmptyState title="No appointments yet" description="Patient requests assigned to you will appear here." />
          ) : (
            <AppointmentTable appointments={appointments.data} user={user} />
          )}
        </Paper>
      )}

      <Box className="overview-lower">
        <Paper className="welcome-card" elevation={0}>
          <Box className="welcome-copy">
            <Chip label="CLINIC WORKSPACE" size="small" className="welcome-chip" />
            <Typography variant="h5" fontWeight={750} sx={{ mt: 2 }}>
              A little more connected. A lot more cared for.
            </Typography>
            <Typography color="text.secondary" sx={{ mt: 1, maxWidth: 480 }}>
              Browse your care team and manage clinic appointments in one secure place.
            </Typography>
            <Stack direction="row" spacing={1.2} sx={{ mt: 3 }}>
              <Button variant="contained" endIcon={<ArrowForwardRoundedIcon />} onClick={() => onNavigate(user.role === 'patient' ? 'appointments' : 'doctors')}>
                {user.role === 'patient' ? 'Book an appointment' : 'Explore doctors'}
              </Button>
              {staff && <Button variant="text" onClick={() => onNavigate('patients')}>View patients</Button>}
            </Stack>
          </Box>
          <Box className="welcome-art" aria-hidden="true">
            <div className="welcome-orbit orbit-one" />
            <div className="welcome-orbit orbit-two" />
            <Avatar className="welcome-symbol"><LocalHospitalRoundedIcon /></Avatar>
            <span className="orbit-dot orbit-dot-one" />
            <span className="orbit-dot orbit-dot-two" />
          </Box>
        </Paper>
        <Paper className="setup-card" elevation={0}>
          <Typography variant="subtitle1" fontWeight={750}>Your workspace</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5, mb: 2.5 }}>
            A quick look at what’s ready.
          </Typography>
          <Stack spacing={1.7}>
            <SetupRow label="Secure sign-in" value="Connected" done />
            <SetupRow label="Doctor directory" value={doctors.isSuccess ? 'Connected' : 'Loading'} done={doctors.isSuccess} />
            {staff && <SetupRow label="Patient directory" value={patients.isSuccess ? 'Connected' : 'Loading'} done={patients.isSuccess} />}
            <SetupRow label="Appointment booking" value={appointments.isSuccess ? 'Connected' : 'Loading'} done={appointments.isSuccess} />
          </Stack>
        </Paper>
      </Box>
    </>
  );
}

function SetupRow({ label, value, done = false }: { label: string; value: string; done?: boolean }) {
  return (
    <Box className="setup-row">
      <span className={`setup-status${done ? ' setup-status-done' : ''}`}>{done ? '✓' : '·'}</span>
      <Typography variant="body2" sx={{ flex: 1 }}>{label}</Typography>
      <Typography variant="caption" color={done ? 'success.main' : 'text.secondary'} fontWeight={600}>{value}</Typography>
    </Box>
  );
}

function FormField(props: React.ComponentProps<typeof TextField>) {
  return <TextField {...props} size="small" fullWidth />;
}

function clinicDateString(date: Date) {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  }).format(date);
}

function timeAsMinutes(value: string) {
  const [hours, minutes] = value.slice(0, 5).split(':').map(Number);
  return hours * 60 + minutes;
}

function appointmentSlotOptions(
  availability: DoctorAvailability | undefined,
  date: string,
): Array<{ time: string; booked: boolean }> {
  if (!availability) return [];
  const duration = availability.duration_minutes + availability.buffer_minutes;
  const opening = timeAsMinutes(availability.workday_start_time);
  const closing = timeAsMinutes(availability.workday_end_time);
  const booked = availability.booked_periods.map((period) => ({
    start: timeAsMinutes(period.start_time),
    end: timeAsMinutes(period.end_time),
  }));
  const slots: Array<{ time: string; booked: boolean }> = [];

  for (let start = opening; start + duration <= closing; start += availability.duration_minutes) {
    const end = start + duration;
    const overlapsBooking = booked.some((period) => start < period.end && end > period.start);
    const timeLabel = `${String(Math.floor(start / 60)).padStart(2, '0')}:${String(start % 60).padStart(2, '0')}`;
    const isInPast = new Date(`${date}T${timeLabel}:00+05:30`).getTime() <= Date.now();
    if (!isInPast) slots.push({ time: timeLabel, booked: overlapsBooking });
  }

  return slots;
}

function DoctorDialog({
  open,
  doctor,
  onClose,
}: {
  open: boolean;
  doctor: Doctor | null;
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const [form, setForm] = useState({
    full_name: doctor?.full_name ?? '',
    username: doctor?.username ?? '',
    email: doctor?.email ?? '',
    password: '',
    specialization: doctor?.specialization ?? '',
    consultation_fee: doctor ? String(doctor.consultation_fee_minor / 100) : '',
    appointment_duration_minutes: String(doctor?.appointment_duration_minutes ?? 15),
    appointment_buffer_minutes: String(doctor?.appointment_buffer_minutes ?? 10),
    workday_start_time: doctor ? doctor.workday_start_time.slice(0, 5) : '09:00',
    workday_end_time: doctor ? doctor.workday_end_time.slice(0, 5) : '17:00',
    currency_code: doctor?.currency_code ?? 'INR',
    phone: doctor?.phone ?? '',
    bio: doctor?.bio ?? '',
    is_active: doctor?.is_active ?? true,
  });

  const mutation = useMutation({
    mutationFn: () => {
      if (doctor) {
        return doctorsApi.update(doctor.id, {
          full_name: form.full_name,
          specialization: form.specialization,
          consultation_fee_minor: Math.round(Number(form.consultation_fee) * 100),
          appointment_duration_minutes: Number(form.appointment_duration_minutes),
          appointment_buffer_minutes: Number(form.appointment_buffer_minutes),
          workday_start_time: form.workday_start_time,
          workday_end_time: form.workday_end_time,
          currency_code: form.currency_code,
          phone: form.phone,
          bio: form.bio || null,
          is_active: form.is_active,
        });
      }
      const payload: DoctorInput = {
        full_name: form.full_name,
        username: form.username,
        email: form.email.trim() || undefined,
        password: form.password,
        specialization: form.specialization,
        consultation_fee_minor: Math.round(Number(form.consultation_fee) * 100),
        appointment_duration_minutes: Number(form.appointment_duration_minutes),
        appointment_buffer_minutes: Number(form.appointment_buffer_minutes),
        workday_start_time: form.workday_start_time,
        workday_end_time: form.workday_end_time,
        currency_code: form.currency_code,
        phone: form.phone,
        bio: form.bio || undefined,
      };
      return doctorsApi.create(payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['doctors'] });
      onClose();
    },
  });

  const set = (key: keyof typeof form, value: string | boolean) => setForm((current) => ({ ...current, [key]: value }));
  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle className="dialog-heading">
        <Typography className="eyebrow">{doctor ? 'CARE TEAM PROFILE' : 'ADD TO YOUR CARE TEAM'}</Typography>
        <Typography variant="h5" fontWeight={750}>{doctor ? 'Edit doctor' : 'Add a doctor'}</Typography>
      </DialogTitle>
      <DialogContent>
        {mutation.isError && <Alert severity="error" sx={{ mb: 2 }}>{getErrorMessage(mutation.error)}</Alert>}
        <Stack spacing={2} sx={{ pt: 1 }}>
          <FormField label="Full name" value={form.full_name} onChange={(e) => set('full_name', e.target.value)} required />
          {!doctor && <FormField label="Username" value={form.username} onChange={(e) => set('username', e.target.value)} inputProps={{ minLength: 3, maxLength: 64, pattern: '[A-Za-z0-9][A-Za-z0-9._-]*' }} helperText="3–64 letters, numbers, dots, underscores, or hyphens." required />}
          <FormField label="Mobile number" type="tel" autoComplete="tel" value={form.phone} onChange={(e) => set('phone', e.target.value)} required />
          {!doctor && <FormField label="Email address (optional)" type="email" value={form.email} onChange={(e) => set('email', e.target.value)} />}
          {!doctor && <FormField label="Temporary password" type="password" helperText="At least 12 characters" value={form.password} onChange={(e) => set('password', e.target.value)} required />}
          <FormField label="Specialization" value={form.specialization} onChange={(e) => set('specialization', e.target.value)} required />
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
            <FormField
              label="Appointment duration (minutes)"
              type="number"
              value={form.appointment_duration_minutes}
              onChange={(e) => set('appointment_duration_minutes', e.target.value)}
              inputProps={{ min: 5, max: 240, step: 5 }}
              helperText="5–240 minutes"
              required
            />
            <FormField
              label="Buffer after appointment (minutes)"
              type="number"
              value={form.appointment_buffer_minutes}
              onChange={(e) => set('appointment_buffer_minutes', e.target.value)}
              inputProps={{ min: 0, max: 120, step: 5 }}
              helperText="0–120 minutes"
              required
            />
          </Stack>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
            <FormField
              label="Daily opening time (IST)"
              type="time"
              value={form.workday_start_time}
              onChange={(e) => set('workday_start_time', e.target.value)}
              InputLabelProps={{ shrink: true }}
              helperText="Same hours every day"
              required
            />
            <FormField
              label="Daily closing time (IST)"
              type="time"
              value={form.workday_end_time}
              onChange={(e) => set('workday_end_time', e.target.value)}
              InputLabelProps={{ shrink: true }}
              helperText="Bookings use IST"
              required
            />
          </Stack>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
            <FormField
              label="Consultation fee"
              type="number"
              value={form.consultation_fee}
              onChange={(e) => set('consultation_fee', e.target.value)}
              inputProps={{ min: 0, step: 0.01 }}
              InputProps={{ startAdornment: <InputAdornment position="start">{form.currency_code}</InputAdornment> }}
              required
            />
            <FormField
              select
              label="Currency"
              value={form.currency_code}
              onChange={(e) => set('currency_code', e.target.value)}
            >
              <MenuItem value="INR">INR — Indian Rupee</MenuItem>
              <MenuItem value="USD">USD — US Dollar</MenuItem>
              <MenuItem value="EUR">EUR — Euro</MenuItem>
              <MenuItem value="GBP">GBP — Pound Sterling</MenuItem>
            </FormField>
          </Stack>
          <FormField label="Short bio (optional)" multiline minRows={2} value={form.bio} onChange={(e) => set('bio', e.target.value)} />
          {doctor && (
            <Box className="active-toggle">
              <Box>
                <Typography variant="body2" fontWeight={650}>Active in directory</Typography>
                <Typography variant="caption" color="text.secondary">Inactive doctors are hidden from patients.</Typography>
              </Box>
              <Switch checked={form.is_active} onChange={(e) => set('is_active', e.target.checked)} />
            </Box>
          )}
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2.5 }}>
        <Button onClick={onClose} color="inherit">Cancel</Button>
        <Button
          variant="contained"
          disabled={mutation.isPending || !form.full_name.trim() || !form.phone.trim() || !form.specialization.trim() || !form.consultation_fee || !form.appointment_duration_minutes || !form.appointment_buffer_minutes || !form.workday_start_time || !form.workday_end_time || form.workday_end_time <= form.workday_start_time || (!doctor && (form.username.trim().length < 3 || form.password.length < 12))}
          onClick={() => mutation.mutate()}
        >
          {mutation.isPending ? 'Saving…' : doctor ? 'Save changes' : 'Add doctor'}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function PatientDialog({
  open,
  patient,
  onClose,
}: {
  open: boolean;
  patient: Patient | null;
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const [form, setForm] = useState({
    full_name: patient?.full_name ?? '',
    username: patient?.username ?? '',
    email: patient?.email ?? '',
    password: '',
    date_of_birth: patient?.date_of_birth ?? '',
    phone: patient?.phone ?? '',
  });
  const mutation = useMutation({
    mutationFn: () => {
      if (patient) {
        return patientsApi.update(patient.id, {
          full_name: form.full_name,
          date_of_birth: form.date_of_birth || null,
          phone: form.phone,
        });
      }
      const payload: PatientInput = {
        full_name: form.full_name,
        username: form.username,
        email: form.email.trim() || undefined,
        password: form.password,
        date_of_birth: form.date_of_birth || undefined,
        phone: form.phone,
      };
      return patientsApi.create(payload);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['patients'] });
      onClose();
    },
  });

  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="sm">
      <DialogTitle className="dialog-heading">
        <Typography className="eyebrow">{patient ? 'PATIENT DETAILS' : 'PATIENT INTAKE'}</Typography>
        <Typography variant="h5" fontWeight={750}>{patient ? 'Edit patient' : 'Register a patient'}</Typography>
      </DialogTitle>
      <DialogContent>
        {mutation.isError && <Alert severity="error" sx={{ mb: 2 }}>{getErrorMessage(mutation.error)}</Alert>}
        <Stack spacing={2} sx={{ pt: 1 }}>
          <FormField label="Full name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required />
          {!patient && <FormField label="Username" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} inputProps={{ minLength: 3, maxLength: 64, pattern: '[A-Za-z0-9][A-Za-z0-9._-]*' }} helperText="3–64 letters, numbers, dots, underscores, or hyphens." required />}
          <FormField label="Mobile number" type="tel" autoComplete="tel" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} required />
          {!patient && <FormField label="Email address (optional)" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />}
          {!patient && <FormField label="Temporary password" type="password" helperText="At least 12 characters" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} required />}
          <FormField
            label="Date of birth (optional)"
            type="date"
            value={form.date_of_birth}
            onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })}
            InputLabelProps={{ shrink: true }}
            inputProps={{ max: new Date().toISOString().slice(0, 10) }}
          />
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2.5 }}>
        <Button onClick={onClose} color="inherit">Cancel</Button>
        <Button
          variant="contained"
          disabled={mutation.isPending || !form.full_name.trim() || !form.phone.trim() || (!patient && (form.username.trim().length < 3 || form.password.length < 12))}
          onClick={() => mutation.mutate()}
        >
          {mutation.isPending ? 'Saving…' : patient ? 'Save changes' : 'Register patient'}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function DoctorsPage({ canCreate, canEdit }: { canCreate: boolean; canEdit: boolean }) {
  const [search, setSearch] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [selected, setSelected] = useState<Doctor | null>(null);
  const query = useQuery({ queryKey: ['doctors'], queryFn: () => doctorsApi.list() });
  const filtered = useMemo(
    () => (query.data?.items ?? []).filter((doctor) =>
      `${doctor.full_name} ${doctor.username} ${doctor.specialization} ${doctor.email ?? ''} ${doctor.phone ?? ''}`.toLowerCase().includes(search.toLowerCase()),
    ),
    [query.data?.items, search],
  );

  return (
    <>
      <PageHeading
        eyebrow="YOUR CARE TEAM"
        title="Doctors"
        description="The people at the heart of your clinic."
        action={canCreate ? <Button variant="contained" startIcon={<AddRoundedIcon />} onClick={() => { setSelected(null); setDialogOpen(true); }}>Add doctor</Button> : undefined}
      />
      <Paper className="directory-panel" elevation={0}>
        <Box className="directory-toolbar">
          <Box>
            <Typography variant="subtitle1" fontWeight={750}>Doctor directory</Typography>
            <Typography variant="body2" color="text.secondary">
              {query.data ? `${query.data.total} ${query.data.total === 1 ? 'doctor' : 'doctors'} in your directory` : 'Your care team profiles'}
            </Typography>
          </Box>
          <TextField
            className="search-field"
            size="small"
            placeholder="Search doctors"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            InputProps={{ startAdornment: <InputAdornment position="start"><SearchRoundedIcon fontSize="small" /></InputAdornment> }}
          />
        </Box>
        {query.isLoading ? <LoadingState /> : query.error ? <ErrorState error={query.error} /> : filtered.length === 0 ? (
          <EmptyState title={search ? 'No matching doctors' : 'Your directory is ready for its first doctor'} description={search ? 'Try another name or specialty.' : 'Add your care team so everyone knows who’s here to help.'} />
        ) : (
          <TableContainer>
            <Table className="directory-table">
              <TableHead><TableRow><TableCell>DOCTOR</TableCell><TableCell>SPECIALTY</TableCell><TableCell>CONSULTATION FEE</TableCell><TableCell>VISIT / BUFFER</TableCell><TableCell>HOURS (IST)</TableCell><TableCell>STATUS</TableCell></TableRow></TableHead>
              <TableBody>
                {filtered.map((doctor) => (
                  <TableRow
                    key={doctor.id}
                    hover={canEdit}
                    className={canEdit ? 'clickable-row' : ''}
                    onClick={() => { if (canEdit) { setSelected(doctor); setDialogOpen(true); } }}
                  >
                    <TableCell>
                      <Box className="person-cell">
                        <Avatar className="person-avatar doctor-avatar">{initials(doctor.full_name)}</Avatar>
                        <Box>
                          <Typography variant="body2" fontWeight={700}>{doctor.full_name}</Typography>
                          <Typography variant="caption" color="text.secondary">
                            @{doctor.username} · {doctor.email || 'Email not provided'}
                          </Typography>
                        </Box>
                      </Box>
                    </TableCell>
                    <TableCell><Chip label={doctor.specialization} size="small" className="specialty-chip" /></TableCell>
                    <TableCell>{formatFee(doctor.consultation_fee_minor, doctor.currency_code)}</TableCell>
                    <TableCell>{doctor.appointment_duration_minutes} min / {doctor.appointment_buffer_minutes} min</TableCell>
                    <TableCell>{doctor.workday_start_time.slice(0, 5)}–{doctor.workday_end_time.slice(0, 5)}</TableCell>
                    <TableCell><Chip label={doctor.is_active ? 'Active' : 'Inactive'} size="small" className={doctor.is_active ? 'status-chip status-active' : 'status-chip'} /></TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Paper>
      {(canCreate || canEdit) && <DoctorDialog key={selected?.id ?? 'new-doctor'} open={dialogOpen} doctor={canEdit ? selected : null} onClose={() => setDialogOpen(false)} />}
    </>
  );
}

function PatientsPage() {
  const [search, setSearch] = useState('');
  const [dialogOpen, setDialogOpen] = useState(false);
  const [selected, setSelected] = useState<Patient | null>(null);
  const query = useQuery({ queryKey: ['patients'], queryFn: () => patientsApi.list() });
  const filtered = useMemo(
    () => (query.data?.items ?? []).filter((patient) =>
      `${patient.full_name} ${patient.username} ${patient.email ?? ''} ${patient.phone ?? ''}`.toLowerCase().includes(search.toLowerCase()),
    ),
    [query.data?.items, search],
  );

  return (
    <>
      <PageHeading
        eyebrow="PATIENT CARE"
        title="Patients"
        description="Thoughtful care begins with knowing who’s coming through the door."
        action={<Button variant="contained" startIcon={<AddRoundedIcon />} onClick={() => { setSelected(null); setDialogOpen(true); }}>Register patient</Button>}
      />
      <Paper className="directory-panel" elevation={0}>
        <Box className="directory-toolbar">
          <Box>
            <Typography variant="subtitle1" fontWeight={750}>Patient directory</Typography>
            <Typography variant="body2" color="text.secondary">
              {query.data ? `${query.data.total} ${query.data.total === 1 ? 'patient' : 'patients'} registered` : 'Clinic patient profiles'}
            </Typography>
          </Box>
          <TextField
            className="search-field"
            size="small"
            placeholder="Search patients"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            InputProps={{ startAdornment: <InputAdornment position="start"><SearchRoundedIcon fontSize="small" /></InputAdornment> }}
          />
        </Box>
        {query.isLoading ? <LoadingState /> : query.error ? <ErrorState error={query.error} /> : filtered.length === 0 ? (
          <EmptyState title={search ? 'No matching patients' : 'Your patient list is ready'} description={search ? 'Try another name or phone number.' : 'Register a patient to get started with your clinic directory.'} />
        ) : (
          <TableContainer>
            <Table className="directory-table">
              <TableHead><TableRow><TableCell>PATIENT</TableCell><TableCell>PHONE</TableCell><TableCell>DATE OF BIRTH</TableCell><TableCell>PROFILE</TableCell></TableRow></TableHead>
              <TableBody>
                {filtered.map((patient) => (
                  <TableRow key={patient.id} hover className="clickable-row" onClick={() => { setSelected(patient); setDialogOpen(true); }}>
                    <TableCell>
                      <Box className="person-cell">
                        <Avatar className="person-avatar patient-avatar">{initials(patient.full_name)}</Avatar>
                        <Box>
                          <Typography variant="body2" fontWeight={700}>{patient.full_name}</Typography>
                          <Typography variant="caption" color="text.secondary">
                            @{patient.username} · {patient.email || 'Email not provided'}
                          </Typography>
                        </Box>
                      </Box>
                    </TableCell>
                    <TableCell>{patient.phone || <Typography variant="body2" color="text.disabled">Not provided</Typography>}</TableCell>
                    <TableCell>{patient.date_of_birth ? new Date(`${patient.date_of_birth}T00:00:00`).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' }) : <Typography variant="body2" color="text.disabled">Not provided</Typography>}</TableCell>
                    <TableCell><Chip label="On file" size="small" className="status-chip status-active" /></TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Paper>
      <PatientDialog key={selected?.id ?? 'new-patient'} open={dialogOpen} patient={selected} onClose={() => setDialogOpen(false)} />
    </>
  );
}

function ReceptionistDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const queryClient = useQueryClient();
  const [form, setForm] = useState<ReceptionistInput>({
    full_name: '',
    username: '',
    email: '',
    password: '',
    phone: '',
  });
  const mutation = useMutation({
    mutationFn: () => staffApi.createReceptionist(form),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['receptionists'] });
      setForm({ full_name: '', username: '', email: '', password: '', phone: '' });
      onClose();
    },
  });

  const close = () => {
    setForm({ full_name: '', username: '', email: '', password: '', phone: '' });
    mutation.reset();
    onClose();
  };

  return (
    <Dialog open={open} onClose={close} fullWidth maxWidth="sm">
      <DialogTitle className="dialog-heading">
        <Typography className="eyebrow">TEAM ACCESS</Typography>
        <Typography variant="h5" fontWeight={750}>Add a receptionist</Typography>
      </DialogTitle>
      <DialogContent>
        {mutation.isError && <Alert severity="error" sx={{ mb: 2 }}>{getErrorMessage(mutation.error)}</Alert>}
        <Stack spacing={2} sx={{ pt: 1 }}>
          <FormField
            label="Full name"
            autoComplete="name"
            value={form.full_name}
            onChange={(event) => setForm({ ...form, full_name: event.target.value })}
            required
          />
          <FormField
            label="Username"
            autoComplete="username"
            value={form.username}
            onChange={(event) => setForm({ ...form, username: event.target.value })}
            inputProps={{ minLength: 3, maxLength: 64, pattern: '[A-Za-z0-9][A-Za-z0-9._-]*' }}
            helperText="3–64 letters, numbers, dots, underscores, or hyphens."
            required
          />
          <FormField
            label="Mobile number"
            type="tel"
            autoComplete="tel"
            value={form.phone}
            onChange={(event) => setForm({ ...form, phone: event.target.value })}
            required
          />
          <FormField
            label="Email address (optional)"
            type="email"
            autoComplete="email"
            value={form.email}
            onChange={(event) => setForm({ ...form, email: event.target.value })}
          />
          <FormField
            label="Temporary password"
            type="password"
            autoComplete="new-password"
            helperText="Use at least 12 characters."
            value={form.password}
            onChange={(event) => setForm({ ...form, password: event.target.value })}
            inputProps={{ minLength: 12, maxLength: 128 }}
            required
          />
        </Stack>
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2.5 }}>
        <Button onClick={close} color="inherit">Cancel</Button>
        <Button
          variant="contained"
          disabled={mutation.isPending || !form.full_name.trim() || form.username.trim().length < 3 || !form.phone.trim() || form.password.length < 12}
          onClick={() => mutation.mutate()}
        >
          {mutation.isPending ? 'Creating…' : 'Create receptionist'}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function StaffPage() {
  const [dialogOpen, setDialogOpen] = useState(false);
  const query = useQuery({
    queryKey: ['receptionists'],
    queryFn: () => staffApi.listReceptionists(),
  });

  return (
    <>
      <PageHeading
        eyebrow="TEAM ACCESS"
        title="Staff"
        description="Manage receptionist accounts for your clinic."
        action={<Button variant="contained" startIcon={<AddRoundedIcon />} onClick={() => setDialogOpen(true)}>Add receptionist</Button>}
      />
      <Paper className="directory-panel" elevation={0}>
        <Box className="directory-toolbar">
          <Box>
            <Typography variant="subtitle1" fontWeight={750}>Receptionists</Typography>
            <Typography variant="body2" color="text.secondary">
              {query.data ? `${query.data.length} ${query.data.length === 1 ? 'receptionist' : 'receptionists'}` : 'Clinic staff accounts'}
            </Typography>
          </Box>
        </Box>
        {query.isLoading ? <LoadingState /> : query.error ? <ErrorState error={query.error} /> : !query.data?.length ? (
          <EmptyState title="No receptionists yet" description="Add a receptionist to give them a secure clinic account." />
        ) : (
          <TableContainer>
            <Table className="directory-table">
              <TableHead>
                <TableRow>
                  <TableCell>NAME</TableCell>
                  <TableCell>USERNAME</TableCell>
                  <TableCell>MOBILE</TableCell>
                  <TableCell>EMAIL</TableCell>
                  <TableCell>STATUS</TableCell>
                  <TableCell>CREATED</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {query.data.map((receptionist) => (
                  <TableRow key={receptionist.id}>
                    <TableCell>{receptionist.full_name}</TableCell>
                    <TableCell>{receptionist.username}</TableCell>
                    <TableCell>{receptionist.phone || 'Required at next sign-in'}</TableCell>
                    <TableCell>{receptionist.email || 'Not provided'}</TableCell>
                    <TableCell>
                      <Chip
                        label={receptionist.is_active ? 'Active' : 'Inactive'}
                        size="small"
                        className={receptionist.is_active ? 'status-chip status-active' : 'status-chip'}
                      />
                    </TableCell>
                    <TableCell>{new Date(receptionist.created_at).toLocaleDateString()}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </Paper>
      <ReceptionistDialog open={dialogOpen} onClose={() => setDialogOpen(false)} />
    </>
  );
}

function AppointmentsPage({ user }: { user: User }) {
  const isPatient = user.role === 'patient';
  const [doctorId, setDoctorId] = useState('');
  const [appointmentDate, setAppointmentDate] = useState(() => clinicDateString(new Date()));
  const [appointmentTime, setAppointmentTime] = useState('');
  const [reason, setReason] = useState('');
  const queryClient = useQueryClient();
  const appointments = useQuery({
    queryKey: ['appointments'],
    queryFn: () => appointmentsApi.list(),
  });
  const doctors = useQuery({
    queryKey: ['doctors'],
    queryFn: () => doctorsApi.list(),
    enabled: isPatient,
  });
  const selectedDoctor = doctors.data?.items.find(
    (doctor) => String(doctor.id) === doctorId && doctor.is_active,
  );
  const availability = useQuery({
    queryKey: ['doctor-availability', doctorId, appointmentDate],
    queryFn: () => doctorsApi.availability(Number(doctorId), appointmentDate),
    enabled: isPatient && Boolean(doctorId) && Boolean(appointmentDate),
  });
  const slots = appointmentSlotOptions(availability.data, appointmentDate);
  const times = slots.filter((slot) => !slot.booked).map((slot) => slot.time);
  const ownAppointmentsForDay = (appointments.data ?? []).filter((appointment) =>
    ['pending', 'confirmed'].includes(appointment.status)
      && clinicDateString(new Date(appointment.starts_at)) === appointmentDate,
  );
  const booking = useMutation({
    mutationFn: () => appointmentsApi.create({
      doctor_id: Number(doctorId),
      starts_at: new Date(`${appointmentDate}T${appointmentTime}:00+05:30`).toISOString(),
      reason: reason.trim() || undefined,
    }),
    onSuccess: () => {
      setAppointmentTime('');
      setReason('');
      queryClient.invalidateQueries({ queryKey: ['appointments'] });
      queryClient.invalidateQueries({ queryKey: ['doctor-availability', doctorId, appointmentDate] });
    },
  });

  return (
    <>
      <PageHeading
        eyebrow={isPatient ? 'YOUR VISITS' : 'SCHEDULE'}
        title="Appointments"
        description={isPatient
          ? 'Choose a doctor and request a visit at a time that works for you.'
          : staffRoles.includes(user.role)
            ? 'Review and confirm appointment requests across the clinic.'
            : 'Review appointments assigned to you.'}
      />
      {isPatient && (
        <Paper className="directory-panel" elevation={0} sx={{ p: 2.5, mb: 2.5 }}>
          <Typography variant="subtitle1" fontWeight={750}>Request an appointment</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.3, mb: 2 }}>
            Your request will be sent to the clinic as pending. Times are shown in IST. You can book once per day; available times exclude appointments already booked with the doctor.
          </Typography>
          {booking.isError && <Alert severity="error" sx={{ mb: 2 }}>{getErrorMessage(booking.error)}</Alert>}
          {booking.isSuccess && <Alert severity="success" sx={{ mb: 2 }}>Appointment requested. It is now pending with the clinic.</Alert>}
          {doctors.error && <Alert severity="error" sx={{ mb: 2 }}>{getErrorMessage(doctors.error)}</Alert>}
          {availability.error && <Alert severity="error" sx={{ mb: 2 }}>{getErrorMessage(availability.error)}</Alert>}
          {selectedDoctor && (
            <Alert severity="info" sx={{ mb: 2 }}>
              Doctor hours: {selectedDoctor.workday_start_time.slice(0, 5)}–{selectedDoctor.workday_end_time.slice(0, 5)} IST.
              Visit: {selectedDoctor.appointment_duration_minutes} minutes; buffer: {selectedDoctor.appointment_buffer_minutes} minutes.
            </Alert>
          )}
          {ownAppointmentsForDay.map((appointment) => (
            <Alert severity="warning" sx={{ mb: 1 }} key={appointment.id}>
              You already have a {appointment.status} appointment on this date with {appointment.doctor_name} at{' '}
              {new Intl.DateTimeFormat(undefined, {
                timeZone: 'Asia/Kolkata',
                hour: '2-digit',
                minute: '2-digit',
              }).format(new Date(appointment.starts_at))} IST.
            </Alert>
          ))}
          {availability.isLoading && <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>Checking doctor availability…</Typography>}
          {availability.data && (
            <Box sx={{ mb: 2 }}>
              <Typography variant="body2" fontWeight={650} sx={{ mb: 1 }}>
                Other patients’ bookings on {appointmentDate} (IST), including visit buffers
              </Typography>
              {availability.data.booked_periods.length ? (
                <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap">
                  {availability.data.booked_periods.map((period, index) => (
                    <Chip
                      key={`${period.start_time}-${index}`}
                      label={`${period.start_time.slice(0, 5)}–${period.end_time.slice(0, 5)} · Booked`}
                      size="small"
                      className="status-chip"
                    />
                  ))}
                </Stack>
              ) : (
                <Typography variant="body2" color="text.secondary">No other patients have booked this doctor on this date.</Typography>
              )}
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.75 }}>
                Patient details are private. Only times that do not overlap an existing booking can be selected.
              </Typography>
            </Box>
          )}
          <Stack
            component="form"
            direction={{ xs: 'column', sm: 'row' }}
            useFlexGap
            flexWrap="wrap"
            spacing={2}
            onSubmit={(event) => {
              event.preventDefault();
              booking.mutate();
            }}
          >
            <FormField
              select
              label="Doctor"
              value={doctorId}
              onChange={(event) => {
                setDoctorId(event.target.value);
                setAppointmentTime('');
              }}
              required
              disabled={doctors.isLoading || !doctors.data?.items.length}
            >
              {(doctors.data?.items ?? []).filter((doctor) => doctor.is_active).map((doctor) => (
                <MenuItem key={doctor.id} value={doctor.id}>
                  {doctor.full_name} — {doctor.specialization} ({doctor.workday_start_time.slice(0, 5)}–{doctor.workday_end_time.slice(0, 5)} IST; {doctor.appointment_duration_minutes} min visit + {doctor.appointment_buffer_minutes} min buffer)
                </MenuItem>
              ))}
            </FormField>
            <FormField
              label="Appointment date"
              type="date"
              value={appointmentDate}
              onChange={(event) => {
                setAppointmentDate(event.target.value);
                setAppointmentTime('');
              }}
              InputLabelProps={{ shrink: true }}
              inputProps={{ min: clinicDateString(new Date()) }}
              required
            />
            <FormField
              label="Reason (optional)"
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              inputProps={{ maxLength: 1000 }}
            />
            <Button
              type="submit"
              variant="contained"
              disabled={booking.isPending || !doctorId || !appointmentDate || !appointmentTime || !times.includes(appointmentTime) || ownAppointmentsForDay.length > 0 || appointments.isLoading}
              sx={{ minWidth: 160, minHeight: 40 }}
            >
              {booking.isPending ? 'Requesting…' : 'Request visit'}
            </Button>
          </Stack>
          {availability.data && (
            <Box sx={{ mt: 2 }}>
              <Typography variant="body2" fontWeight={650} sx={{ mb: 1 }}>
                Choose an available start time (IST)
              </Typography>
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mb: 1 }}>
                Start times are spaced {availability.data.duration_minutes} minutes apart. Each booking reserves {availability.data.duration_minutes + availability.data.buffer_minutes} minutes including the buffer.
              </Typography>
              <Box
                role="group"
                aria-label="Appointment start times"
                sx={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fill, minmax(112px, 1fr))',
                  gap: 1,
                }}
              >
                {slots.map((slot) => {
                  const selected = appointmentTime === slot.time;
                  return (
                    <Button
                      key={slot.time}
                      type="button"
                      size="small"
                      variant={selected ? 'contained' : 'outlined'}
                      color={slot.booked ? 'inherit' : 'success'}
                      disabled={slot.booked || ownAppointmentsForDay.length > 0}
                      aria-pressed={selected}
                      aria-label={`${slot.time} ${slot.booked ? 'booked' : 'available'}`}
                      onClick={() => setAppointmentTime(slot.time)}
                      sx={{
                        minHeight: 44,
                        flexDirection: 'column',
                        lineHeight: 1.25,
                        '&.Mui-disabled': {
                          color: 'text.secondary',
                          borderColor: 'divider',
                          backgroundColor: 'action.hover',
                        },
                      }}
                    >
                      <span>{slot.time}</span>
                      <Typography component="span" variant="caption">
                        {slot.booked ? 'Booked' : 'Available'}
                      </Typography>
                    </Button>
                  );
                })}
              </Box>
            </Box>
          )}
          {selectedDoctor && availability.isSuccess && !times.length && ownAppointmentsForDay.length === 0 && (
            <Alert severity="info" sx={{ mt: 2 }}>No available start times remain for this doctor on this date.</Alert>
          )}
          {doctors.isSuccess && doctors.data.items.filter((doctor) => doctor.is_active).length === 0 && (
            <Alert severity="info" sx={{ mt: 2 }}>No doctors are available to book yet. Please check back later.</Alert>
          )}
        </Paper>
      )}
      <Paper className="directory-panel" elevation={0}>
        <Box className="directory-toolbar">
          <Box>
            <Typography variant="subtitle1" fontWeight={750}>Appointment list</Typography>
            <Typography variant="body2" color="text.secondary">
              {appointments.data ? `${appointments.data.length} ${appointments.data.length === 1 ? 'appointment' : 'appointments'}` : 'Your scheduled visits'}
            </Typography>
          </Box>
        </Box>
        {appointments.isLoading ? <LoadingState /> : appointments.error ? <ErrorState error={appointments.error} /> : !appointments.data?.length ? (
          <EmptyState
            title="No appointments yet"
            description={isPatient ? 'Use the form above to request your first visit.' : 'Patient appointment requests will appear here.'}
          />
        ) : (
          <AppointmentTable appointments={appointments.data} user={user} />
        )}
      </Paper>
    </>
  );
}

function AppointmentTable({ appointments, user }: { appointments: Appointment[]; user: User }) {
  const queryClient = useQueryClient();
  const [rejectingAppointmentId, setRejectingAppointmentId] = useState<number | null>(null);
  const confirmation = useMutation({
    mutationFn: (appointmentId: number) => appointmentsApi.confirm(appointmentId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['appointments'] }),
  });
  const rejection = useMutation({
    mutationFn: (appointmentId: number) => appointmentsApi.reject(appointmentId),
    onSuccess: () => {
      setRejectingAppointmentId(null);
      queryClient.invalidateQueries({ queryKey: ['appointments'] });
    },
  });
  const canConfirm = staffRoles.includes(user.role);
  const sortedAppointments = [...appointments].sort(
    (first, second) => new Date(second.starts_at).getTime() - new Date(first.starts_at).getTime(),
  );

  return (
    <>
      {confirmation.isError && <Alert severity="error" sx={{ m: 2 }}>{getErrorMessage(confirmation.error)}</Alert>}
      <TableContainer>
        <Table className="directory-table">
          <TableHead>
            <TableRow>
              <TableCell>DATE &amp; TIME</TableCell>
              {user.role !== 'patient' && <TableCell>PATIENT</TableCell>}
              <TableCell>DOCTOR</TableCell>
              <TableCell>VISIT / BUFFER</TableCell>
              <TableCell>REASON</TableCell>
              <TableCell>STATUS</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {sortedAppointments.map((appointment) => (
              <TableRow key={appointment.id}>
                <TableCell>{new Date(appointment.starts_at).toLocaleString()}</TableCell>
                {user.role !== 'patient' && <TableCell>{appointment.patient_name}</TableCell>}
                <TableCell>{appointment.doctor_name}</TableCell>
                <TableCell>{appointment.duration_minutes} min / {appointment.buffer_minutes} min</TableCell>
                <TableCell>{appointment.reason || '—'}</TableCell>
                <TableCell>
                  {canConfirm && appointment.status === 'pending' && (
                    <Stack direction="row" spacing={0.5} alignItems="center">
                      <Button
                        size="small"
                        color="success"
                        disabled={confirmation.isPending || rejection.isPending}
                        onClick={() => confirmation.mutate(appointment.id)}
                      >
                        Confirm
                      </Button>
                      <Button
                        size="small"
                        color="error"
                        disabled={confirmation.isPending || rejection.isPending}
                        onClick={() => setRejectingAppointmentId(appointment.id)}
                      >
                        Reject
                      </Button>
                    </Stack>
                  )}
                  <Chip
                    label={appointment.status.charAt(0).toUpperCase() + appointment.status.slice(1)}
                    size="small"
                    className={`status-chip status-${appointment.status}`}
                  />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
      <Dialog
        open={rejectingAppointmentId !== null}
        onClose={() => {
          if (!rejection.isPending) setRejectingAppointmentId(null);
        }}
        fullWidth
        maxWidth="xs"
      >
        <DialogTitle>Reject appointment request?</DialogTitle>
        <DialogContent>
          {rejection.isError && <Alert severity="error" sx={{ mb: 2 }}>{getErrorMessage(rejection.error)}</Alert>}
          <Typography color="text.secondary">
            The patient will see this appointment as rejected and can request another time.
          </Typography>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2.5 }}>
          <Button
            color="inherit"
            disabled={rejection.isPending}
            onClick={() => setRejectingAppointmentId(null)}
          >
            Keep pending
          </Button>
          <Button
            color="error"
            variant="contained"
            disabled={rejection.isPending || rejectingAppointmentId === null}
            onClick={() => {
              if (rejectingAppointmentId !== null) {
                rejection.mutate(rejectingAppointmentId);
              }
            }}
          >
            {rejection.isPending ? 'Rejecting…' : 'Reject appointment'}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
}

function LoadingState() {
  return <Box className="state-box"><CircularProgress size={28} /><Typography color="text.secondary">Loading directory…</Typography></Box>;
}

function ErrorState({ error }: { error: unknown }) {
  return <Box className="state-box"><Alert severity="error">{getErrorMessage(error)}</Alert></Box>;
}

function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <Box className="empty-state">
      <Avatar className="empty-icon"><PeopleAltRoundedIcon /></Avatar>
      <Typography variant="subtitle1" fontWeight={750}>{title}</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ maxWidth: 340 }}>{description}</Typography>
    </Box>
  );
}

function AppShell({ session, onLogout }: { session: Session; onLogout: () => void }) {
  const [page, setPage] = useState<PageName>('overview');
  const [mobileOpen, setMobileOpen] = useState(false);
  const staff = staffRoles.includes(session.user.role);
  const pageTitles: Record<PageName, string> = {
    overview: 'Overview',
    doctors: 'Doctors',
    patients: 'Patients',
    appointments: 'Appointments',
    staff: 'Staff',
  };

  return (
    <Box className="app-shell">
      <Box className="desktop-sidebar">
        <Sidebar page={page} onNavigate={setPage} user={session.user} onLogout={onLogout} />
      </Box>
      <Drawer open={mobileOpen} onClose={() => setMobileOpen(false)} className="mobile-drawer">
        <Sidebar page={page} onNavigate={setPage} user={session.user} onLogout={onLogout} mobile onClose={() => setMobileOpen(false)} />
      </Drawer>
      <Box className="main-column">
        <Box component="header" className="topbar">
          <Toolbar disableGutters className="topbar-inner">
            <IconButton className="mobile-menu-button" onClick={() => setMobileOpen(true)} aria-label="Open navigation">
              <MenuRoundedIcon />
            </IconButton>
            <Typography variant="body2" className="breadcrumb-label">Clinic workspace <span>/</span> {pageTitles[page]}</Typography>
            <Box sx={{ flex: 1 }} />
            <Chip avatar={<Avatar>{initials(session.user.full_name)}</Avatar>} label={session.user.full_name} className="topbar-user" />
          </Toolbar>
        </Box>
        <Box component="main" className="main-content">
          <Box className="content-inner">
            {page === 'overview' && <Overview user={session.user} onNavigate={setPage} />}
            {page === 'doctors' && (
              <DoctorsPage
                canCreate={staff || session.user.role === 'doctor'}
                canEdit={staff}
              />
            )}
            {page === 'patients' && staff && <PatientsPage />}
            {page === 'appointments' && <AppointmentsPage user={session.user} />}
            {page === 'staff' && session.user.role === 'super_admin' && <StaffPage />}
          </Box>
          <Box component="footer" className="app-footer">
            <Typography variant="caption">Caredesk <span>·</span> A calmer way to care</Typography>
            <Typography variant="caption">Secure clinic workspace</Typography>
          </Box>
        </Box>
      </Box>
    </Box>
  );
}

function CompleteMobilePage({
  session,
  onComplete,
  onLogout,
}: {
  session: Session;
  onComplete: (user: User) => void;
  onLogout: () => void;
}) {
  const [phone, setPhone] = useState('');
  const mutation = useMutation({
    mutationFn: () => authApi.completeProfile(phone.trim()),
    onSuccess: onComplete,
  });

  return (
    <Box sx={{ minHeight: '100vh', display: 'grid', placeItems: 'center', p: 2, bgcolor: 'background.default' }}>
      <Paper className="directory-panel" elevation={0} sx={{ width: '100%', maxWidth: 460, p: { xs: 2.5, sm: 4 } }}>
        <Typography className="eyebrow">ACCOUNT SETUP</Typography>
        <Typography variant="h4" fontWeight={750} sx={{ mt: 1 }}>Add your mobile number</Typography>
        <Typography color="text.secondary" sx={{ mt: 1, mb: 3 }}>
          A mobile number is required before you can access the clinic workspace. Signed in as @{session.user.username}.
        </Typography>
        {mutation.isError && <Alert severity="error" sx={{ mb: 2 }}>{getErrorMessage(mutation.error)}</Alert>}
        <Stack
          component="form"
          spacing={2}
          onSubmit={(event) => {
            event.preventDefault();
            mutation.mutate();
          }}
        >
          <FormField
            label="Mobile number"
            type="tel"
            autoComplete="tel"
            value={phone}
            onChange={(event) => setPhone(event.target.value)}
            required
          />
          <Button type="submit" variant="contained" disabled={mutation.isPending || !phone.trim()}>
            {mutation.isPending ? 'Saving…' : 'Save mobile number'}
          </Button>
          <Button type="button" color="inherit" onClick={onLogout}>Sign out</Button>
        </Stack>
      </Paper>
    </Box>
  );
}

export default function App() {
  const [session, setSession] = useState<Session | null>(null);
  const queryClient = useQueryClient();

  const logout = () => {
    void authApi.logout()
      .catch((error: unknown) => {
        console.error('Unable to revoke the refresh token during sign out.', error);
      })
      .finally(() => {
        setAuthTokens(null);
        queryClient.clear();
        setSession(null);
      });
  };

  if (!session) return <LoginPage onLogin={setSession} />;
  if (!session.user.phone) {
    return (
      <CompleteMobilePage
        session={session}
        onComplete={(user) => setSession({ ...session, user })}
        onLogout={logout}
      />
    );
  }
  return <AppShell session={session} onLogout={logout} />;
}
