import React, { useState, useEffect } from 'react';
import { Pencil, CheckCircle2 } from 'lucide-react';

const URGENCY_LEVELS = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'];

export default function SavedCaseEditModal({ isOpen, caseItem, onClose, onUpdate }) {
  const [callerTag, setCallerTag] = useState('');
  const [urgencyScore, setUrgencyScore] = useState(50);
  const [urgencyLevel, setUrgencyLevel] = useState('MEDIUM');
  const [emotion, setEmotion] = useState('');
  const [crimeCategory, setCrimeCategory] = useState('');
  const [transcript, setTranscript] = useState('');

  useEffect(() => {
    if (isOpen && caseItem) {
      setCallerTag(caseItem.caller_tag || '');
      setUrgencyScore(Number(caseItem.urgency_score ?? 50));
      setUrgencyLevel(caseItem.urgency_level || 'MEDIUM');
      setEmotion(caseItem.dominant_emotion || '');
      setCrimeCategory(caseItem.triage_insights?.crime_category || '');
      setTranscript(caseItem.transcript?.raw_redacted || '');
    }
  }, [isOpen, caseItem]);

  if (!isOpen || !caseItem) return null;

  const handleSubmit = (e) => {
    e.preventDefault();
    const score = Math.max(0, Math.min(100, Number(urgencyScore) || 0));
    const updated = {
      ...caseItem,
      caller_tag: callerTag.trim() || caseItem.caller_tag,
      urgency_score: score,
      urgency_level: urgencyLevel,
      dominant_emotion: emotion.trim() || caseItem.dominant_emotion,
      transcript: {
        ...(caseItem.transcript || {}),
        raw_redacted: transcript,
      },
      triage_insights: {
        ...(caseItem.triage_insights || {}),
        crime_category:
          crimeCategory.trim() || caseItem.triage_insights?.crime_category || 'General Cyber Incident',
      },
    };
    onUpdate(updated);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fadeIn">
      <form
        onSubmit={handleSubmit}
        className="bg-[#FAF9F5] dark:bg-[#111923] border border-[#B18B56] rounded-xl w-full max-w-lg shadow-2xl overflow-hidden"
      >
        <div className="px-5 py-3.5 border-b border-[#E2DDD3] dark:border-[#223043] bg-[#F1EFE8]/70 dark:bg-[#0b1118]/80 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Pencil className="w-4 h-4 text-[#477F7C] dark:text-[#55B7AE]" />
            <h2 className="font-serif text-sm font-bold text-[#111923] dark:text-[#F1EFE8]">
              Edit Saved Case
            </h2>
            <span className="font-mono text-[10px] text-[#B18B56]">{caseItem.call_id}</span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-[#8C969E] hover:text-[#111923] dark:hover:text-white p-1 rounded transition-colors font-mono text-sm"
          >
            ✕
          </button>
        </div>

        <div className="p-5 space-y-3.5 max-h-[70vh] overflow-y-auto">
          <p className="text-[11px] font-mono text-[#477F7C] dark:text-[#55B7AE]">
            Change the fields below, then click Update Case to save the changes to this record.
          </p>

          <div className="space-y-1.5">
            <label className="text-xs font-mono font-semibold text-[#111923] dark:text-[#FAF9F5] block">
              Caller Description
            </label>
            <input
              type="text"
              value={callerTag}
              onChange={(e) => setCallerTag(e.target.value)}
              className="w-full bg-white dark:bg-[#0b1118] border border-[#E2DDD3] dark:border-[#223043] rounded-md px-3 py-2 text-xs text-[#111923] dark:text-[#FAF9F5] focus:outline-none focus:border-[#477F7C]"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-xs font-mono font-semibold text-[#111923] dark:text-[#FAF9F5] block">
                Urgency Score (0-100)
              </label>
              <input
                type="number"
                min="0"
                max="100"
                value={urgencyScore}
                onChange={(e) => setUrgencyScore(e.target.value)}
                className="w-full bg-white dark:bg-[#0b1118] border border-[#E2DDD3] dark:border-[#223043] rounded-md px-3 py-2 text-xs font-mono text-[#111923] dark:text-[#FAF9F5] focus:outline-none focus:border-[#477F7C]"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-mono font-semibold text-[#111923] dark:text-[#FAF9F5] block">
                Urgency Level
              </label>
              <select
                value={urgencyLevel}
                onChange={(e) => setUrgencyLevel(e.target.value)}
                className="w-full bg-white dark:bg-[#0b1118] border border-[#E2DDD3] dark:border-[#223043] rounded-md px-3 py-2 text-xs font-mono text-[#111923] dark:text-[#FAF9F5] focus:outline-none focus:border-[#477F7C]"
              >
                {URGENCY_LEVELS.map((level) => (
                  <option key={level} value={level}>
                    {level}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-xs font-mono font-semibold text-[#111923] dark:text-[#FAF9F5] block">
                Emotion
              </label>
              <input
                type="text"
                value={emotion}
                onChange={(e) => setEmotion(e.target.value)}
                className="w-full bg-white dark:bg-[#0b1118] border border-[#E2DDD3] dark:border-[#223043] rounded-md px-3 py-2 text-xs text-[#111923] dark:text-[#FAF9F5] focus:outline-none focus:border-[#477F7C]"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-mono font-semibold text-[#111923] dark:text-[#FAF9F5] block">
                Crime Category
              </label>
              <input
                type="text"
                value={crimeCategory}
                onChange={(e) => setCrimeCategory(e.target.value)}
                className="w-full bg-white dark:bg-[#0b1118] border border-[#E2DDD3] dark:border-[#223043] rounded-md px-3 py-2 text-xs text-[#111923] dark:text-[#FAF9F5] focus:outline-none focus:border-[#477F7C]"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-mono font-semibold text-[#111923] dark:text-[#FAF9F5] block">
              Transcript
            </label>
            <textarea
              rows={3}
              value={transcript}
              onChange={(e) => setTranscript(e.target.value)}
              className="w-full bg-white dark:bg-[#0b1118] border border-[#E2DDD3] dark:border-[#223043] rounded-md px-3 py-2 text-xs text-[#111923] dark:text-[#FAF9F5] focus:outline-none focus:border-[#477F7C] resize-none"
            />
          </div>
        </div>

        <div className="px-5 py-3 border-t border-[#E2DDD3] dark:border-[#223043] bg-[#F1EFE8]/70 dark:bg-[#0b1118]/80 flex items-center justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="px-3.5 py-1.5 rounded border border-[#E2DDD3] dark:border-[#223043] text-xs font-mono text-[#647078] hover:text-[#111923] dark:text-[#9AA6AC] dark:hover:text-white"
          >
            Cancel
          </button>
          <button
            type="submit"
            className="px-4 py-1.5 rounded bg-[#477F7C] hover:bg-[#3B6C69] text-white text-xs font-mono font-semibold shadow-sm flex items-center gap-1.5"
          >
            <CheckCircle2 size={13} />
            <span>Update Case</span>
          </button>
        </div>
      </form>
    </div>
  );
}
