import { useState } from "react";
import type { User } from "../types";
import { api } from "../services/api";

export default function Login({
  onLogin,
  onSwitchToRegister,
}: {
  onLogin: (user: User) => void;
  onSwitchToRegister: () => void;
}) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await api.login({ username, password });
      const user = await api.me();
      onLogin(user);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Login failed. Please try again.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-form">
      <div className="auth-header">
        <div className="auth-brand">DukaanAI</div>
        <p className="auth-subtitle">Kirana ka hisaab, aawaaz se</p>
      </div>

      <h2>Sign In</h2>
      <p className="muted">Enter your shopkeeper account details</p>

      {error && <p className="bad">{error}</p>}

      <form onSubmit={handleSubmit} className="auth-form-body">
        <div className="form-field">
          <label>Username</label>
          <input
            type="text"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="e.g. rajesh"
            required
            minLength={3}
            autoComplete="username"
          />
        </div>
        <div className="form-field password-field">
          <label>Password</label>
          <div className="password-input-wrapper">
            <input
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              required
              minLength={6}
              autoComplete="current-password"
            />
            <button
              type="button"
              className="password-toggle"
              onClick={() => setShowPassword(!showPassword)}
              aria-label={showPassword ? "Hide password" : "Show password"}
            >
              {showPassword ? "🙈" : "👁️"}
            </button>
          </div>
        </div>
        <button className="btn btn-primary" type="submit" disabled={submitting}>
          {submitting ? "Signing in&hellip;" : "Sign In"}
        </button>
      </form>

      <p className="muted auth-hint">
        Don&rsquo;t have an account?{" "}
        <button
          type="button"
          className="link-button"
          onClick={onSwitchToRegister}
        >
          Create an account
        </button>
      </p>
    </div>
  );
}