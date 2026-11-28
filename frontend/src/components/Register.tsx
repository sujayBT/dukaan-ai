import { useState } from "react";
import type { User } from "../types";
import { api } from "../services/api";

export default function Register({
  onRegister,
  onSwitchToLogin,
}: {
  onRegister: (user: User) => void;
  onSwitchToLogin: () => void;
}) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    if (password.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }
    if (username.length < 3) {
      setError("Username must be at least 3 characters.");
      return;
    }

    setSubmitting(true);
    try {
      await api.register({ username, password });
      // After registration, log in automatically
      await api.login({ username, password });
      const currentUser = await api.me();
      onRegister(currentUser);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Registration failed. Please try again.",
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-form">
      <h2>Create Account</h2>
      <p className="muted">Register your shopkeeper account</p>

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
            maxLength={50}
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
            maxLength={128}
          />
        </div>
        <div className="form-field">
          <label>Confirm Password</label>
          <input
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            placeholder="&bull;&bull;&bull;&bull;&bull;&bull;"
            required
            minLength={6}
          />
        </div>
        <button className="btn btn-primary" type="submit" disabled={submitting}>
          {submitting ? "Creating account&hellip;" : "Create Account"}
        </button>
      </form>

      <p className="muted auth-hint">
        Already have an account?{" "}
        <button type="button" className="link-button" onClick={onSwitchToLogin}>
          Sign In
        </button>
      </p>
    </div>
  );
}