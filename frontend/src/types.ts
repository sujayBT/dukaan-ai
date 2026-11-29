export type TxType = "sale" | "expense";

export interface User {
  id: number;
  username: string;
  created_at: string;
}

export interface ParsedItem {
  description: string;
  amount: number;
  type: TxType | null;
}

export interface BatchTransactionItem {
  type: TxType;
  amount: number;
  description: string;
}

export interface BatchTransactionResponse {
  items: Transaction[];
  total: number;
  count: number;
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
  items: ParsedItem[] | null;
  total: number | null;
  is_multi: boolean;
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