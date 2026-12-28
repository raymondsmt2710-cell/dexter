import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../auth";
import { validateRegisterForm } from "../authValidation";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";

export default function Register() {
  const navigate = useNavigate();
  const { register } = useAuth();
  const [nama, setNama] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const handleSubmit = async () => {
    setSubmitError(null);
    const result = validateRegisterForm({ nama, email, password });
    setErrors(result.errors);
    if (!result.valid) {
      return;
    }
    setSaving(true);
    try {
      await register(nama.trim(), email.trim(), password);
      navigate("/proyek");
    } catch (caught) {
      setSubmitError(caught instanceof Error ? caught.message : "Gagal mendaftar.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="Akun"
        title="Daftar akun Dexter"
        lede="Akun dipakai untuk menyimpan proyek perkiraan awal Anda. Jangan memakai kata sandi yang sama dengan akun penting lain."
      />

      {submitError && <Alert>{submitError}</Alert>}

      <form
        className="dexter-form panel auth-panel"
        onSubmit={(event) => {
          event.preventDefault();
          void handleSubmit();
        }}
      >
        <label>
          <span>Nama</span>
          <input
            type="text"
            autoComplete="name"
            value={nama}
            aria-invalid={Boolean(errors.nama)}
            aria-describedby={errors.nama ? "register-nama-error" : undefined}
            onChange={(event) => setNama(event.target.value)}
          />
          {errors.nama && (
            <small id="register-nama-error" className="field-error">
              {errors.nama}
            </small>
          )}
        </label>

        <label>
          <span>Email</span>
          <input
            type="email"
            autoComplete="email"
            value={email}
            aria-invalid={Boolean(errors.email)}
            aria-describedby={errors.email ? "register-email-error" : undefined}
            onChange={(event) => setEmail(event.target.value)}
          />
          {errors.email && (
            <small id="register-email-error" className="field-error">
              {errors.email}
            </small>
          )}
        </label>

        <label>
          <span>Kata sandi (minimal 8 karakter)</span>
          <input
            type="password"
            autoComplete="new-password"
            value={password}
            aria-invalid={Boolean(errors.password)}
            aria-describedby={errors.password ? "register-password-error" : undefined}
            onChange={(event) => setPassword(event.target.value)}
          />
          {errors.password && (
            <small id="register-password-error" className="field-error">
              {errors.password}
            </small>
          )}
        </label>

        <div className="dexter-form-full auth-actions">
          <button type="submit" disabled={saving}>
            {saving ? "Memproses…" : "Daftar"}
          </button>
          <Link to="/masuk">Sudah punya akun? Masuk</Link>
        </div>
      </form>
    </div>
  );
}
