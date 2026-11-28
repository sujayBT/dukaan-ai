import { useCallback, useState } from "react";
import { api } from "../services/api";
import type { Transaction, TxType } from "../types";
import { formatSignedINR, formatDateTime } from "../utils/currency";

type Filter = "all" | TxType;

export default function TransactionList({ initialTransactions }: { initialTransactions: Transaction[] }) {
  const [transactions, setTransactions] = useState<Transaction[]>(initialTransactions);
  const [filter, setFilter] = useState<Filter>("all");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.listTransactions(filter === "all" ? undefined : filter);
      setTransactions(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load transactions");
    } finally {
      setLoading(false);
    }
  }, [filter]);

  const filtered = transactions.filter(
    (tx) => filter === "all" || tx.type === filter,
  );

  return (
    <section className="card">
      <h2>Transaction History</h2>
      <div className="chips">
        <button
          className={`chip ${filter === "all" ? "active" : ""}`}
          onClick={() => setFilter("all")}
        >
          All
        </button>
        <button
          className={`chip ${filter === "sale" ? "active" : ""}`}
          onClick={() => setFilter("sale")}
        >
          Sales
        </button>
        <button
          className={`chip ${filter === "expense" ? "active" : ""}`}
          onClick={() => setFilter("expense")}
        >
          Expenses
        </button>
      </div>
      {error && <p className="bad">{error}</p>}
      {loading && <p className="muted">Loading&hellip;</p>}
      {filtered.length === 0 ? (
        <p className="empty">No transactions found.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Date</th>
              <th>Description</th>
              <th className="align-right">Type</th>
              <th className="align-right">Amount</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((tx) => (
              <tr key={tx.id}>
                <td>{formatDateTime(tx.date)}</td>
                <td>{tx.description}</td>
                <td className="align-right">
                  <span className={`type-badge ${tx.type}`}>{tx.type === "sale" ? "Sale" : "Expense"}</span>
                </td>
                <td className={`align-right amount ${tx.type}`}>
                  {formatSignedINR(tx.amount, tx.type === "sale")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {!loading && !error && (
        <button className="btn btn-outline" onClick={() => void load()}>
          Refresh
        </button>
      )}
    </section>
  );
}