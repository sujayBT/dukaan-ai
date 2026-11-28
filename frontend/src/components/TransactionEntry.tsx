import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../services/api";
import type { ParseResult, TxType } from "../types";
import { formatINR } from "../utils/currency";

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
  const [parsed, setParsed] = useState<ParseResult | null>(null);
  const [listening, setListening] = useState(false);
  const [voiceStatus, setVoiceStatus] = useState<"idle" | "listening" | "recognizing" | "parsing" | "error">("idle");
  const [saving, setSaving] = useState(false);
  const [status, setStatus] = useState<{ kind: "idle" | "success" | "error"; message: string }>({
    kind: "idle",
    message: "",
  });

  // Manual entry form state — always available so users can save manually
  // even when natural-language parsing fails or returns no transaction type.
  const [manualType, setManualType] = useState<TxType>("sale");
  const [manualAmount, setManualAmount] = useState("");
  const [manualDescription, setManualDescription] = useState("");
  const [manualSaving, setManualSaving] = useState(false);

  const parseTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (recognitionCtor) {
      const rec = new recognitionCtor() as SpeechRecognition;
      rec.lang = "en-IN";
      rec.continuous = false;
      rec.interimResults = true;

      rec.onresult = (event: SpeechRecognitionEvent) => {
        let transcript = "";
        let isFinal = false;
        for (let i = event.resultIndex; i < event.results.length; i++) {
          transcript += event.results[i][0].transcript;
          if (event.results[i].isFinal) isFinal = true;
        }
        setText(transcript);
        if (isFinal) {
          setVoiceStatus("parsing");
          if (transcript.trim()) {
            void runParse(transcript);
          }
          rec.stop();
        } else {
          setVoiceStatus("recognizing");
        }
      };

      rec.onerror = () => {
        setListening(false);
        setVoiceStatus("error");
        setStatus({
          kind: "error",
          message: "Voice recognition failed. Use the text box instead.",
        });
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
      try {
        recognition?.abort();
      } catch {
        /* ignore */
      }
    };
  }, [recognitionCtor]);

  const startListening = () => {
    if (!recognition) return;
    setStatus({ kind: "idle", message: "" });
    setParsed(null);
    try {
      recognition.start();
      setListening(true);
      setVoiceStatus("listening");
    } catch {
      setListening(false);
      setVoiceStatus("error");
    }
  };

  const stopListening = () => {
    setListening(false);
    try {
      recognition?.stop();
    } catch {
      /* ignore */
    }
  };

  const runParse = async (t: string) => {
    setText(t);
    try {
      const result = await api.parseText(t);
      setParsed(result);
      setVoiceStatus("idle");
      setStatus({ kind: "idle", message: "" });
    } catch {
      setVoiceStatus("error");
      setStatus({
        kind: "error",
        message: "Could not parse. Type the details and save manually.",
      });
      setParsed(null);
    }
  };

  const handleTextChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setText(value);
    if (parseTimeoutRef.current) clearTimeout(parseTimeoutRef.current);
    if (value.trim()) {
      parseTimeoutRef.current = setTimeout(() => void runParse(value), 400);
    } else {
      setParsed(null);
      setStatus({ kind: "idle", message: "" });
    }
  };

  const handleConfirmSave = async () => {
    if (!parsed?.type || parsed.amount == null || parsed.amount <= 0) {
      setStatus({
        kind: "error",
        message: "Please enter a valid sale or expense with an amount.",
      });
      return;
    }
    setSaving(true);
    try {
      await api.createTransaction({
        type: parsed.type,
        amount: parsed.amount,
        description: parsed.description ?? text,
      });
      setStatus({ kind: "success", message: "Transaction saved!" });
      setText("");
      setParsed(null);
      setSaving(false);
      await onSave();
    } catch (err) {
      setSaving(false);
      setStatus({
        kind: "error",
        message: err instanceof Error ? err.message : "Save failed.",
      });
    }
  };

  const handleCancel = () => {
    setParsed(null);
    setStatus({ kind: "idle", message: "" });
  };

  const handleManualSave = useCallback(async () => {
    if (!manualType || !manualDescription.trim()) {
      setStatus({
        kind: "error",
        message: "Please fill in all fields.",
      });
      return;
    }
    const amount = parseFloat(manualAmount.replace(/,/g, ""));
    if (!amount || amount <= 0 || !isFinite(amount)) {
      setStatus({
        kind: "error",
        message: "Please enter a valid amount.",
      });
      return;
    }
    setManualSaving(true);
    try {
      await api.createTransaction({
        type: manualType,
        amount,
        description: manualDescription.trim(),
      });
      setStatus({ kind: "success", message: "Transaction saved!" });
      setManualAmount("");
      setManualDescription("");
      setManualSaving(false);
      await onSave();
    } catch (err) {
      setManualSaving(false);
      setStatus({
        kind: "error",
        message: err instanceof Error ? err.message : "Save failed.",
      });
    }
  }, [manualType, manualAmount, manualDescription]);

  const handleManualCancel = () => {
    setManualType("sale");
    setManualAmount("");
    setManualDescription("");
    setStatus({ kind: "idle", message: "" });
  };

  // Manual form is always available — users can type details directly
  // even when parsing succeeds, fails, or returns no transaction type.

  return (
    <section className="card">
      <h2>Add Transaction</h2>
      <p className="hint">
        Speak or type. Example: &ldquo;I sold rice for 500 rupees&rdquo; or
        &ldquo;I spent 200 rupees on transport&rdquo;
      </p>

      <div className="voice-row">
        <button
          className={`mic ${listening ? "listening" : ""}`}
          aria-label={listening ? "Listening&hellip;" : "Start voice input"}
          aria-pressed={listening}
          onMouseDown={startListening}
          onMouseUp={stopListening}
          onTouchStart={(e) => {
            e.preventDefault();
            startListening();
          }}
          onTouchEnd={stopListening}
        >
          {listening ? (
            <>
              <span className="mic-dot" aria-hidden="true"></span>
              Listening&hellip;
            </>
          ) : (
            <span aria-hidden="true" style={{ fontSize: "1.5rem", marginRight: "6px" }}>
              &#127926;
            </span>
          )}
        </button>
        <div className="voice-status">
          {voiceSupported === null ? (
            <span className="muted">Checking voice support&hellip;</span>
          ) : voiceSupported ? (
            <>
              {voiceStatus === "listening" && (
                <span className="ok" style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
                  <span className="mic-dot" style={{ width: "8px", height: "8px" }}></span>
                  Listening&hellip;
                </span>
              )}
              {voiceStatus === "recognizing" && (
                <span className="ok">Recognizing speech&hellip;</span>
              )}
              {voiceStatus === "parsing" && (
                <span className="ok">Parsing&hellip;</span>
              )}
              {voiceStatus === "error" && (
                <span className="bad">Voice error &mdash; type below</span>
              )}
              {voiceStatus === "idle" && (
                <span className="ok">
                  Voice: English (India) &nbsp;&bull;&nbsp; press and hold to speak
                </span>
              )}
            </>
          ) : (
            <span className="bad">
              Voice not supported in this browser &mdash; type below
            </span>
          )}
        </div>
      </div>

      <div className="input-row">
        <input
          type="text"
          value={text}
          onChange={handleTextChange}
          placeholder="e.g. I spent 200 rupees on transport"
          spellCheck
        />
      </div>

      <div className="preview manual-form">
          <h3>Enter details manually</h3>
          <div className="form-row">
            <label className="label">Type</label>
            <div className="type-select">
              <button
                className={`type-chip ${manualType === "sale" ? "active" : ""}`}
                onClick={() => setManualType("sale")}
              >
                Sale
              </button>
              <button
                className={`type-chip ${manualType === "expense" ? "active" : ""}`}
                onClick={() => setManualType("expense")}
              >
                Expense
              </button>
            </div>
          </div>
          <div className="form-row">
            <label className="label">Amount (₹)</label>
            <input
              type="text"
              value={manualAmount}
              onChange={(e) => setManualAmount(e.target.value.replace(/[^0-9.,]/g, ""))}
              placeholder="e.g. 200"
              spellCheck={false}
            />
          </div>
          <div className="form-row">
            <label className="label">Description</label>
            <input
              type="text"
              value={manualDescription}
              onChange={(e) => setManualDescription(e.target.value)}
              placeholder="e.g. rice"
            />
          </div>
          <div className="preview-actions">
            <button className="btn btn-outline" onClick={handleManualCancel} disabled={manualSaving}>
              Cancel
            </button>
            <button className="btn btn-primary" onClick={handleManualSave} disabled={manualSaving}>
              {manualSaving ? "Saving&hellip;" : "Save transaction"}
            </button>
          </div>
        </div>

      {parsed && (
        <div className="preview">
          <h3>Confirm before saving</h3>
          <div className="preview-field">
            <span className="label">Type</span>
            <span className={`badge ${parsed.type}`}>
              {parsed.type === "sale" ? "Sale" : "Expense"}
            </span>
          </div>
          <div className="preview-field">
            <span className="label">Amount</span>
            <span className="amount">
              {parsed.amount == null ? "-" : formatINR(parsed.amount)}
            </span>
          </div>
          <div className="preview-field">
            <span className="label">Description</span>
            <span className="desc">{parsed.description ?? text}</span>
          </div>
          <p className="parser-note">
            Parsed by a simple local rule-based parser (no AI model). Please
            check the details before saving.
          </p>
          <div className="preview-actions">
            <button className="btn btn-outline" onClick={handleCancel} disabled={saving}>
              Cancel
            </button>
            <button className="btn btn-primary" onClick={handleConfirmSave} disabled={saving}>
              {saving ? "Saving&hellip;" : "Save transaction"}
            </button>
          </div>
        </div>
      )}

      {status.kind !== "idle" && (
        <div className={`toast toast-${status.kind}`} role="status" aria-live="polite">
          {status.message}
        </div>
      )}
    </section>
  );
}