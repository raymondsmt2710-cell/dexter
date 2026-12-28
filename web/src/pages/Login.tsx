import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../auth";
import { validateLoginForm } from "../authValidation";
import Alert from "../components/Alert";
import PageHeader from "../components/PageHeader";

export default function Login() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const handleSubmit = async () => {
    setSubmitError(null);
    const result = validateLoginForm({ email, password });
    setErrors(result.errors);
    if (!result.valid) {
      return;
    }
    setSaving(true);
    try {
      await login(email.trim(), password);
      navigate("/proyek");
    } catch (caught) {
      setSubmitError(caught instanceof Error ? caught.message : "Gagal masuk.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="dexter-page">
      <PageHeader
        eyebrow="Akun"
        title="Masuk ke Dexter"
        lede="Setelah masuk, proyek yang Anda simpan tercatat atas nama akun Anda dan dapat dibuka kembali kapan saja."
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
          <span>Email</span>
          <input
            type="email"
            autoComplete="email"
            value={email}
            aria-invalid={Boolean(errors.email)}
            aria-describedby={errors.email ? "login-email-error" : undefined}
            onChange={(event) => setEmail(event.target.value)}
          />
          {errors.email && (
            <small id="login-email-error" className="field-error">
              {errors.email}
            </small>
          )}
        </label>

        <label>
          <span>Kata sandi</span>
          <input
            type="password"
            autoComplete="current-password"
            value={password}
            aria-invalid={Boolean(errors.password)}
            aria-describedby={errors.password ? "login-password-error" : undefined}
            onChange={(event) => setPassword(event.target.value)}
          />
          {errors.password && (
            <small id="login-password-error" className="field-error">
              {errors.password}
            </small>
          )}
        </label>

        <div className="dexter-form-full auth-actions">
          <button type="submit" disabled={saving}>
            {saving ? "Memproses…" : "Masuk"}
          </button>
          <Link to="/daftar">Belum punya akun? Daftar</Link>
        </div>
      </form>
    </div>
  );
}
