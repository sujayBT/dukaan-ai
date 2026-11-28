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
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await api.login({ username, password });
      // api.me() returns the user info after login sets the cookie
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
      <h2>Welcome to DukaanAI</h2>
      <p className="muted">Sign in to your shopkeeper account</p>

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
          />
        </div>
        <div className="form-field">
          <label>Password</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="&bull;&bull;&bull;&bull;&bull;&bull;"
            required
            minLength={6}
          />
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
          Register
        </button>
      </p>
    </div>
  );
}