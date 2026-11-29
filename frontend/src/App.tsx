import { useCallback, useEffect, useState } from "react";
import Dashboard from "./components/Dashboard";
import TransactionEntry from "./components/TransactionEntry";
import TransactionList from "./components/TransactionList";
import Login from "./components/Login";
import Register from "./components/Register";
import type { Summary, Transaction, User } from "./types";
import { api } from "./services/api";

type Tab = "dashboard" | "entry" | "list";
type View = "login" | "register" | "app";

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [view, setView] = useState<View>("login");
  const [tab, setTab] = useState<Tab>("dashboard");
  const [summary, setSummary] = useState<Summary | null>(null);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Check for existing session on load
  useEffect(() => {
    const checkSession = async () => {
      try {
        const currentUser = await api.me();
        setUser(currentUser);
      } catch {
        setUser(null);
      } finally {
        setAuthLoading(false);
      }
    };
    void checkSession();
  }, []);

  // When session check completes and a user is found, switch to the app view.
  // This runs in an effect (not during render) so it's safe to call setView.
  useEffect(() => {
    if (!authLoading && user) {
      setView("app");
    }
  }, [authLoading, user]);

  const refresh = useCallback(async () => {
    if (!user) return;
    setLoading(true);
    setError(null);
    try {
      const [sum, txs] = await Promise.all([
        api.getSummary(),
        api.listTransactions(),
      ]);
      setSummary(sum);
      setTransactions(txs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load data");
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    if (user) {
      void refresh();
    }
  }, [user, refresh]);

  const handleSave = useCallback(async () => {
    if (!user) return;
    await refresh();
  }, [user, refresh]);

  const handleLogin = useCallback(async (u: User) => {
    setUser(u);
    setView("app");
    void refresh();
  }, [refresh]);

  const handleLogout = useCallback(async () => {
    try {
      await api.logout();
    } catch {
      /* ignore logout errors */
    } finally {
      setUser(null);
      setView("login");
      setTab("dashboard");
      setSummary(null);
      setTransactions([]);
      setError(null);
    }
  }, []);

  // While checking session, show a loading screen (no state updates during render)
  if (authLoading) {
    return (
      <div className="app">
        <section className="card">
          <p className="muted">Loading&hellip;</p>
        </section>
      </div>
    );
  }

  if (view === "login") {
    return (
      <div className="app">
        <section className="card">
          <div className="brand">DukaanAI</div>
          <Login onLogin={handleLogin} onSwitchToRegister={() => setView("register")} />
        </section>
      </div>
    );
  }

  if (view === "register") {
    return (
      <div className="app">
        <section className="card">
          <div className="brand">DukaanAI</div>
          <Register onRegister={handleLogin} onSwitchToLogin={() => setView("login")} />
        </section>
      </div>
    );
  }

  // Authenticated app view
  return (
    <div className="app">
      <header className="header">
        <div className="brand">DukaanAI</div>
        <div className="subtitle">
          Kirana ka hisaab, aawaaz se &mdash; {user?.username}
        </div>
        <button className="btn btn-outline" onClick={handleLogout}>
          Logout
        </button>
      </header>

      <nav className="tabs">
        <button
          className={`tab ${tab === "dashboard" ? "active" : ""}`}
          onClick={() => setTab("dashboard")}
        >
          Dashboard
        </button>
        <button
          className={`tab ${tab === "entry" ? "active" : ""}`}
          onClick={() => setTab("entry")}
        >
          Add Transaction
        </button>
        <button
          className={`tab ${tab === "list" ? "active" : ""}`}
          onClick={() => setTab("list")}
        >
          History
        </button>
      </nav>

      {loading ? (
        <section className="card">
          <p className="muted">Loading&hellip;</p>
        </section>
      ) : error ? (
        <section className="card">
          <p className="bad">{error}</p>
          <button className="btn btn-primary" onClick={() => void refresh()}>
            Try again
          </button>
        </section>
      ) : tab === "dashboard" ? (
        <Dashboard summary={summary!} recent={transactions.slice(0, 6)} />
      ) : tab === "entry" ? (
        <TransactionEntry
          onSave={handleSave}
          currentUser={user ?? undefined}
        />
      ) : (
        <TransactionList initialTransactions={transactions} />
      )}

      <footer className="footer">
        DukaanAI &mdash; simple local transaction parser, no API key required
      </footer>
    </div>
  );
}