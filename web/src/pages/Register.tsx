import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../auth";
import { validateRegisterForm } from "../authValidation";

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
      <p className="eyebrow">Akun</p>
      <h2>Daftar akun Dexter</h2>
      <p className="lede">
        Akun dipakai untuk menyimpan proyek perkiraan awal Anda. Jangan memakai kata
        sandi yang sama dengan akun penting lain.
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
          <span>Nama</span>
          <input
            type="text"
            autoComplete="name"
            value={nama}
            onChange={(event) => setNama(event.target.value)}
          />
          {errors.nama && <small className="field-error">{errors.nama}</small>}
        </label>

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
          <span>Kata sandi (minimal 8 karakter)</span>
          <input
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          {errors.password && <small className="field-error">{errors.password}</small>}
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
