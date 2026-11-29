import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../services/api";
import type { TxType } from "../types";
import { formatINR } from "../utils/currency";

interface SpeechRecognitionExtended extends SpeechRecognition {
  onstart: ((this: SpeechRecognition, ev: Event) => void) | null;
  onerror: ((this: SpeechRecognition, ev: Event) => void) | null;
}

interface SpeechRecognitionErrorEventLike {
  error: string;
  message?: string;
}

type EditableItem = {
  id: string;
  description: string;
  amount: string;
  type: TxType | null;
};

export default function TransactionEntry({
  onSave,
  currentUser,
}: { onSave: () => void; currentUser?: { username?: string } }) {
  const recognitionCtor =
    (window as unknown as {
      SpeechRecognition?: typeof SpeechRecognition;
      webkitSpeechRecognition?: typeof SpeechRecognition;
    }).SpeechRecognition ??
    (window as unknown as {
      webkitSpeechRecognition?: typeof SpeechRecognition;
    }).webkitSpeechRecognition;

  const [recognition, setRecognition] = useState<SpeechRecognition | null>(null);
  const [voiceSupported, setVoiceSupported] = useState<boolean | null>(null);
  const [text, setText] = useState("");
  const [rawTranscript, setRawTranscript] = useState("");
  const [items, setItems] = useState<EditableItem[]>([]);
  const [listening, setListening] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState<"idle" | "listening" | "recognizing" | "parsing" | "error">("idle");
  const [saving, setSaving] = useState(false);
  const [status, setStatus] = useState<{ kind: "idle" | "success" | "error"; message: string }>({
    kind: "idle",
    message: "",
  });

  const [manualType, setManualType] = useState<TxType>("sale");
  const [manualAmount, setManualAmount] = useState("");
  const [manualDescription, setManualDescription] = useState("");
  const [manualSaving, setManualSaving] = useState(false);

  const parseTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const finalTranscriptRef = useRef("");
  const sessionIdRef = useRef(0);
  const manualEditRef = useRef(false);

  useEffect(() => {
    if (recognitionCtor) {
      const rec = new recognitionCtor() as SpeechRecognitionExtended;
      rec.lang = "en-IN";
      rec.continuous = true;
      rec.interimResults = true;
      finalTranscriptRef.current = "";
      rec.onstart = () => {};
      rec.onresult = (event: SpeechRecognitionEvent) => {
        if (manualEditRef.current) return;
        let interimTranscript = "";
        let isFinal = false;
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const transcript = event.results[i][0].transcript;
          if (event.results[i].isFinal) {
            finalTranscriptRef.current += transcript;
            isFinal = true;
          } else {
            interimTranscript += transcript;
          }
        }
        setText(finalTranscriptRef.current + interimTranscript);
        if (isFinal && finalTranscriptRef.current.trim()) {
          setVoiceStatus("parsing");
          rec.stop();
          void runParse(finalTranscriptRef.current.trim());
        } else if (interimTranscript.trim() || finalTranscriptRef.current.trim()) {
          setVoiceStatus("recognizing");
        }
      };
      rec.onerror = (event: Event) => {
        const err = event as unknown as SpeechRecognitionErrorEventLike;
        setListening(false);
        setVoiceStatus("error");
        let message = "Voice recognition failed. Use the text box instead.";
        switch (err.error) {
          case "no-speech": message = "No speech detected. Please try again."; break;
          case "audio-capture": message = "No microphone available. Use the text box instead."; break;
          case "not-allowed":
          case "service-not-allowed": message = "Microphone permission denied. Use the text box instead."; break;
          case "network": message = "Network error. Use the text box instead."; break;
          case "aborted": message = "Recognition aborted."; break;
        }
        setStatus({ kind: "error", message });
        console.error("Speech recognition error:", err.error, err.message);
      };
      rec.onend = () => {
        setListening(false);
        if (voiceStatus === "listening" || voiceStatus === "recognizing") {
          setVoiceStatus("idle");
        }
      };
      setRecognition(rec);
      setVoiceSupported(true);
    } else {
      setVoiceSupported(false);
    }
    return () => {
      if (parseTimeoutRef.current) clearTimeout(parseTimeoutRef.current);
      try { recognition?.abort(); } catch { /* ignore */ }
    };
  }, [recognitionCtor]);

  const toggleListening = () => {
    if (!recognition) return;
    if (listening) {
      setListening(false);
      setVoiceStatus("idle");
      try { recognition.stop(); } catch { /* ignore */ }
      return;
    }
    sessionIdRef.current += 1;
    finalTranscriptRef.current = "";
    manualEditRef.current = false;
    setStatus({ kind: "idle", message: "" });
    setItems([]);
    setText("");
    try {
      recognition.start();
      setListening(true);
      setVoiceStatus("listening");
    } catch {
      setListening(false);
      setVoiceStatus("error");
    }
  };

  const runParse = async (t: string) => {
    setRawTranscript(t);
    setText(t);
    try {
      const result = await api.parseTextMulti(t);
      setVoiceStatus("idle");
      setStatus({ kind: "idle", message: "" });
      if (result.is_multi && result.items && result.items.length > 0) {
        const editableItems: EditableItem[] = result.items.map((it, idx) => ({
          id: `${idx}-${Date.now()}`,
          description: it.description,
          amount: String(it.amount),
          type: it.type ?? null,
        }));
        setItems(editableItems);
      } else if (result.type && result.amount != null && result.amount > 0) {
        const editableItems: EditableItem[] = [{
          id: `0-${Date.now()}`,
          description: result.description ?? t,
          amount: String(result.amount),
          type: result.type,
        }];
        setItems(editableItems);
      } else {
        setItems([]);
      }
    } catch {
      setVoiceStatus("error");
      setStatus({ kind: "error", message: "Could not parse. Type the details and save manually." });
      setItems([]);
    }
  };

  const handleTextChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setText(value);
    setItems([]);
    setStatus({ kind: "idle", message: "" });
    manualEditRef.current = true;
    if (parseTimeoutRef.current) clearTimeout(parseTimeoutRef.current);
    if (value.trim()) {
      parseTimeoutRef.current = setTimeout(() => void runParse(value), 400);
    }
  };

  const updateItem = (id: string, field: keyof EditableItem, value: string | TxType | null) => {
    setItems(items.map((it) => (it.id === id ? { ...it, [field]: value } : it)));
  };

  const removeItem = (id: string) => {
    setItems(items.filter((it) => it.id !== id));
  };

  const parseAmount = (s: string): number | null => {
    const n = parseFloat(s.replace(/,/g, ""));
    if (!n || n <= 0 || !isFinite(n)) return null;
    return n;
  };

  const getItemError = (it: EditableItem): string | null => {
    if (!it.description.trim()) return "Description is required.";
    const amt = parseAmount(it.amount);
    if (!amt) return "Amount must be a positive number.";
    if (it.type === null) return "Please select Sale or Expense.";
    return null;
  };

  const allItemsValid = () => {
    return items.length > 0 && items.every((it) => getItemError(it) === null);
  };

  const totalAmount = () => {
    return items.reduce((sum, it) => {
      const amt = parseAmount(it.amount);
      return sum + (amt ?? 0);
    }, 0);
  };

  const handleConfirmSave = async () => {
    if (!allItemsValid()) {
      setStatus({ kind: "error", message: "Please fix all items before saving." });
      return;
    }
    setSaving(true);
    try {
      const payload = {
        items: items.map((it) => ({
          type: it.type!,
          amount: parseAmount(it.amount)!,
          description: it.description.trim(),
        })),
      };
      await api.createTransactionsBatch(payload);
      setStatus({ kind: "success", message: `${items.length} transactions saved!` });
      setText("");
      setRawTranscript("");
      setItems([]);
      setSaving(false);
      await onSave();
    } catch (err) {
      setSaving(false);
      setStatus({ kind: "error", message: err instanceof Error ? err.message : "Save failed." });
    }
  };

  const handleCancel = () => {
    setItems([]);
    setText("");
    setRawTranscript("");
    setStatus({ kind: "idle", message: "" });
  };

  const handleManualSave = useCallback(async () => {
    if (!manualType || !manualDescription.trim()) {
      setStatus({ kind: "error", message: "Please fill in all fields." });
      return;
    }
    const amount = parseAmount(manualAmount);
    if (!amount) {
      setStatus({ kind: "error", message: "Please enter a valid amount." });
      return;
    }
    setManualSaving(true);
    try {
      await api.createTransaction({ type: manualType, amount, description: manualDescription.trim() });
      setStatus({ kind: "success", message: "Transaction saved!" });
      setManualAmount("");
      setManualDescription("");
      setManualType("sale");
      setManualSaving(false);
      setText("");
      setItems([]);
      await onSave();
    } catch (err) {
      setManualSaving(false);
      setStatus({ kind: "error", message: err instanceof Error ? err.message : "Save failed." });
    }
  }, [manualType, manualAmount, manualDescription]);

  const manualFormValid = () => {
    return !!manualType && !!manualDescription.trim() && parseAmount(manualAmount) !== null;
  };

  const handleManualCancel = () => {
    setManualType("sale");
    setManualAmount("");
    setManualDescription("");
    setStatus({ kind: "idle", message: "" });
  };

  const showManualForm = items.length === 0 && text.trim().length > 0;


  return (
    <section className="card">
      <h2>Add Transaction</h2>
      <p className="hint">Speak or type. Example: &ldquo;I sold rice for 500 rupees&rdquo; or &ldquo;I spent 200 rupees on transport&rdquo;</p>

      <div className="voice-row">
        <button className={`mic ${listening ? "listening" : ""}`} aria-label={listening ? "Stop listening" : "Start voice input"} aria-pressed={listening} onClick={toggleListening}>
          {listening ? (<><span className="mic-dot" aria-hidden="true"></span> Listening&hellip;</>) : (<span aria-hidden="true" style={{ fontSize: "1.5rem", marginRight: "6px" }}>&#127926;</span>)}
        </button>
        <div className="voice-status">
          {voiceSupported === null ? (<span className="muted">Checking voice support&hellip;</span>) : voiceSupported ? (
            <>
              {voiceStatus === "listening" && (<span className="ok" style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}><span className="mic-dot" style={{ width: "8px", height: "8px" }}></span> Listening&hellip;</span>)}
              {voiceStatus === "recognizing" && <span className="ok">Recognizing speech&hellip;</span>}
              {voiceStatus === "parsing" && <span className="ok">Parsing&hellip;</span>}
              {voiceStatus === "error" && <span className="bad">Voice error &mdash; type below</span>}
              {voiceStatus === "idle" && <span className="ok">Voice: English (India) &nbsp;&bull;&nbsp; click to speak</span>}
            </>
          ) : (<span className="bad">Voice not supported in this browser &mdash; type below</span>)}
        </div>
      </div>

      <div className="input-row">
        <input type="text" value={text} onChange={handleTextChange} placeholder="e.g. I spent 200 rupees on transport" spellCheck />
      </div>

      {items.length > 0 ? (
        <div className="preview">
          <h3>Confirm before saving</h3>
          <div className="multi-items">
            <table>
              <thead><tr><th>Description</th><th className="align-right">Amount</th><th className="align-right">Type</th><th className="align-right">Action</th></tr></thead>
              <tbody>
                {items.map((it, idx) => {
                  const error = getItemError(it);
                  return (
                    <tr key={it.id}>
                      <td><input type="text" value={it.description} onChange={(e) => updateItem(it.id, "description", e.target.value)} placeholder="Description" /></td>
                      <td className="align-right"><input type="text" value={it.amount} onChange={(e) => updateItem(it.id, "amount", e.target.value.replace(/[^0-9.,]/g, ""))} placeholder="0" /></td>
                      <td className="align-right"><div className="type-select"><button className={`type-chip ${it.type === "sale" ? "active" : ""}`} onClick={() => updateItem(it.id, "type", "sale")}>Sale</button><button className={`type-chip ${it.type === "expense" ? "active" : ""}`} onClick={() => updateItem(it.id, "type", "expense")}>Expense</button>{it.type === null && <span className="type-unresolved">Select type</span>}</div></td>
                      <td className="align-right"><button className="btn btn-outline" onClick={() => removeItem(it.id)}>Remove</button></td>
                      {error && <td className="align-right" style={{ color: "#b91c1c", fontSize: "0.8rem" }}>{error}</td>}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="preview-field"><span className="label">Total</span><span className="amount">{formatINR(totalAmount())}</span></div>
          <p className="parser-note">Parsed by a simple local rule-based parser (no AI model). Please check and edit the details before saving.</p>
          <div className="preview-actions"><button className="btn btn-outline" onClick={handleCancel} disabled={saving}>Cancel</button><button className="btn btn-primary" onClick={handleConfirmSave} disabled={saving || !allItemsValid()}>{saving ? "Saving&hellip;" : "Save all transactions"}</button></div>
        </div>
      ) : (
        <>

          {showManualForm && (
            <div className="preview manual-form">
              <h3>Enter details manually</h3>
              <div className="form-row"><label className="label">Type</label><div className="type-select"><button className={`type-chip ${manualType === "sale" ? "active" : ""}`} onClick={() => setManualType("sale")}>Sale</button><button className={`type-chip ${manualType === "expense" ? "active" : ""}`} onClick={() => setManualType("expense")}>Expense</button></div></div>
              <div className="form-row"><label className="label">Amount (₹)</label><input type="text" value={manualAmount} onChange={(e) => setManualAmount(e.target.value.replace(/[^0-9.,]/g, ""))} placeholder="e.g. 200" spellCheck={false} /></div>
              <div className="form-row"><label className="label">Description</label><input type="text" value={manualDescription} onChange={(e) => setManualDescription(e.target.value)} placeholder="e.g. rice" /></div>
              <div className="preview-actions"><button className="btn btn-outline" onClick={handleManualCancel} disabled={manualSaving}>Cancel</button><button className="btn btn-primary" onClick={handleManualSave} disabled={manualSaving || !manualFormValid()}>{manualSaving ? "Saving&hellip;" : "Save transaction"}</button></div>
            </div>
          )}

          {rawTranscript.length > 0 && items.length === 0 && (
            <div className="preview">
              <p className="parser-note">Could not parse: &ldquo;{rawTranscript}&rdquo;. Please enter details manually below.</p>
            </div>
          )}
        </>
      )}

      {status.kind !== "idle" && (
        <div className={`toast toast-${status.kind}`} role="status" aria-live="polite">{status.message}</div>
      )}
    </section>
  );
}
