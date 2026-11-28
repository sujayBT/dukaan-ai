import type { Summary, Transaction } from "../types";
import { formatINR, formatSignedINR } from "../utils/currency";

export default function Dashboard({ summary, recent }: { summary: Summary; recent: Transaction[] }) {
  return (
    <section className="card">
      <h2>Today&rsquo;s Overview</h2>
      <div className="stats">
        <div className="stat sale">
          <div className="label">Today&rsquo;s sales</div>
          <div className="value sale">{formatINR(summary.total_sales)}</div>
          <div className="sub">{summary.sales_count} sale{summary.sales_count !== 1 ? "s" : ""}</div>
        </div>
        <div className="stat expense">
          <div className="label">Today&rsquo;s expenses</div>
          <div className="value expense">{formatINR(summary.total_expenses)}</div>
          <div className="sub">{summary.expense_count} expense{summary.expense_count !== 1 ? "s" : ""}</div>
        </div>
        <div className="stat net">
          <div className="label">Net balance</div>
          <div className="value net">{formatINR(summary.net_balance)}</div>
          <div className="sub">sales − expenses</div>
        </div>
        <div className="stat txns">
          <div className="label">Total transactions</div>
          <div className="value">{summary.total_transactions}</div>
          <div className="sub">recorded today</div>
        </div>
      </div>

      <h3>Recent transactions</h3>
      {recent.length === 0 ? (
        <p className="muted">No transactions yet. Add your first sale or expense.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Time</th>
              <th>Description</th>
              <th className="align-right">Type</th>
              <th className="align-right">Amount</th>
            </tr>
          </thead>
          <tbody>
            {recent.map((tx) => (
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
    </section>
  );
}

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}