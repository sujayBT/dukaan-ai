export type TxType = "sale" | "expense";

export interface User {
  id: number;
  username: string;
  created_at: string;
}

export interface Transaction {
  id: number;
  type: TxType;
  amount: number;
  description: string;
  date: string;
  created_at: string;
}

export interface ParseResult {
  type: TxType | null;
  amount: number | null;
  description: string | null;
  confidence: "low" | "medium" | "high";
  raw: string;
}

export interface Summary {
  date: string;
  total_sales: number;
  total_expenses: number;
  net_balance: number;
  total_transactions: number;
  sales_count: number;
  expense_count: number;
}