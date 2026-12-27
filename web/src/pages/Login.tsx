import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../auth";
import { validateLoginForm } from "../authValidation";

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
      <p className="eyebrow">Akun</p>
      <h2>Masuk ke Dexter</h2>
      <p className="lede">
        Setelah masuk, proyek yang Anda simpan tercatat atas nama akun Anda dan dapat
        dibuka kembali kapan saja.
      </p>

      {submitError && (
        <div className="alert" role="alert">
          <strong>Perhatian.</strong> {submitError}
        </div>
      )}

      <form
        className="dexter-form"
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
            onChange={(event) => setEmail(event.target.value)}
          />
          {errors.email && <small className="field-error">{errors.email}</small>}
        </label>

        <label>
          <span>Kata sandi</span>
          <input
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          {errors.password && <small className="field-error">{errors.password}</small>}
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
