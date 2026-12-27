/** Validasi form akun di sisi klien (selaras dengan aturan API). */

export interface RegisterFormValues {
  nama: string;
  email: string;
  password: string;
}

export interface LoginFormValues {
  email: string;
  password: string;
}

export interface FormValidationResult<K extends string> {
  valid: boolean;
  errors: Partial<Record<K, string>>;
}

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function validateEmail(email: string): string | null {
  const bersih = email.trim().toLowerCase();
  if (!bersih || bersih.length > 254 || !EMAIL_RE.test(bersih)) {
    return "Email tidak valid.";
  }
  return null;
}

export function validatePassword(password: string): string | null {
  if (password.length < 8) {
    return "Kata sandi minimal 8 karakter.";
  }
  if (new TextEncoder().encode(password).length > 72) {
    return "Kata sandi maksimal 72 byte.";
  }
  return null;
}

export function validateName(nama: string): string | null {
  const bersih = nama.trim();
  if (!bersih) {
    return "Nama wajib diisi.";
  }
  if (bersih.length > 120) {
    return "Nama terlalu panjang (maksimal 120 karakter).";
  }
  return null;
}

export function validateRegisterForm(
  values: RegisterFormValues,
): FormValidationResult<keyof RegisterFormValues> {
  const errors: Partial<Record<keyof RegisterFormValues, string>> = {};
  const namaErr = validateName(values.nama);
  if (namaErr) errors.nama = namaErr;
  const emailErr = validateEmail(values.email);
  if (emailErr) errors.email = emailErr;
  const passwordErr = validatePassword(values.password);
  if (passwordErr) errors.password = passwordErr;
  return { valid: Object.keys(errors).length === 0, errors };
}

export function validateLoginForm(
  values: LoginFormValues,
): FormValidationResult<keyof LoginFormValues> {
  const errors: Partial<Record<keyof LoginFormValues, string>> = {};
  const emailErr = validateEmail(values.email);
  if (emailErr) errors.email = emailErr;
  if (!values.password) errors.password = "Kata sandi wajib diisi.";
  return { valid: Object.keys(errors).length === 0, errors };
}
