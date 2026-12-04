"use client";

import { Mic, MicOff, RotateCcw } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import {
  SPEECH_LANGUAGES,
  type SpeechRecognitionLike,
  type SpeechWindow,
} from "@/lib/speech";

type Language = keyof typeof SPEECH_LANGUAGES;

interface VoiceComposerProps {
  value: string;
  onChange: (value: string) => void;
  language: Language;
  onLanguageChange: (language: Language) => void;
  placeholder?: string;
}

export function VoiceComposer({
  value,
  onChange,
  language,
  onLanguageChange,
  placeholder = "Tell Creator OS what you would like to create...",
}: VoiceComposerProps) {
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const [supported, setSupported] = useState(false);
  const [consent, setConsent] = useState(false);
  const [listening, setListening] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    const speechWindow = window as SpeechWindow;
    setSupported(Boolean(speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition));
    return () => recognitionRef.current?.abort();
  }, []);

  function startListening() {
    const speechWindow = window as SpeechWindow;
    const Recognition =
      speechWindow.SpeechRecognition ?? speechWindow.webkitSpeechRecognition;

    if (!Recognition) {
      setMessage("Voice recognition is not available in this browser. You can still type your idea.");
      return;
    }
    if (!consent) {
      setMessage("Please review and accept the voice-processing notice before using the microphone.");
      return;
    }

    const recognition = new Recognition();
    const baseText = value.trim();
    const segments: Record<number, string> = {};
    recognition.lang = SPEECH_LANGUAGES[language];
    recognition.continuous = false;
    recognition.interimResults = true;

    recognition.onresult = (event) => {
      for (let index = event.resultIndex; index < event.results.length; index += 1) {
        segments[index] = event.results[index][0].transcript;
      }
      const recognisedText = Object.keys(segments)
        .sort((a, b) => Number(a) - Number(b))
        .map((key) => segments[Number(key)])
        .join(" ");
      onChange([baseText, recognisedText].filter(Boolean).join(" ").trim());
    };

    recognition.onerror = (event) => {
      setMessage(
        event.error === "not-allowed"
          ? "Microphone permission was not granted. You can type your idea instead."
          : "Voice recognition stopped. Please try again or type your idea.",
      );
      setListening(false);
    };

    recognition.onend = () => setListening(false);
    recognitionRef.current = recognition;
    setMessage("");
    setListening(true);

    try {
      recognition.start();
    } catch {
      setListening(false);
      setMessage("The microphone could not start. Please try again.");
    }
  }

  function stopListening() {
    recognitionRef.current?.stop();
    setListening(false);
  }

  return (
    <section className="voice-composer" aria-label="Voice-first idea composer">
      <div className="voice-composer__top">
        <div>
          <span className="eyebrow">Speak naturally</span>
          <h3>Your idea, in your own words</h3>
        </div>
        <label className="language-select">
          <span className="sr-only">Speech language</span>
          <select
            value={language}
            onChange={(event) => onLanguageChange(event.target.value as Language)}
            aria-label="Speech language"
          >
            <option value="en">English</option>
            <option value="si">සිංහල</option>
            <option value="ta">தமிழ்</option>
          </select>
        </label>
      </div>

      <textarea
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        rows={5}
        maxLength={2000}
        aria-label="Describe your content idea"
      />

      <div className="voice-composer__bottom">
        <div className="voice-consent">
          <label>
            <input
              type="checkbox"
              checked={consent}
              onChange={(event) => setConsent(event.target.checked)}
            />
            <span>
              I understand that my browser may process audio through its speech service.
            </span>
          </label>
          <p>
            Creator OS does not save raw audio. Your transcript is only submitted when you save
            your idea. Check your browser provider&apos;s privacy terms before speaking sensitive
            information.
          </p>
        </div>
        <div className="voice-actions">
          {value && (
            <button
              className="icon-button"
              type="button"
              onClick={() => onChange("")}
              aria-label="Clear idea"
              title="Clear idea"
            >
              <RotateCcw size={17} />
            </button>
          )}
          <button
            className={listening ? "mic-button mic-button--active" : "mic-button"}
            type="button"
            onClick={listening ? stopListening : startListening}
            disabled={!supported && !listening}
            aria-pressed={listening}
          >
            {listening ? <MicOff size={18} /> : <Mic size={18} />}
            {listening ? "Stop listening" : "Speak your idea"}
          </button>
        </div>
      </div>
      {message && <p className="inline-message" role="status">{message}</p>}
      {listening && <p className="listening-indicator" role="status">Listening… speak naturally.</p>}
    </section>
  );
}
