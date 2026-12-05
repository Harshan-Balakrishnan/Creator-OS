export interface SpeechAlternativeLike {
  transcript: string;
}

export interface SpeechResultLike {
  isFinal: boolean;
  0: SpeechAlternativeLike;
}

export interface SpeechEventLike extends Event {
  resultIndex: number;
  results: ArrayLike<SpeechResultLike>;
}

export interface SpeechRecognitionLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((event: SpeechEventLike) => void) | null;
  onerror: ((event: Event & { error?: string }) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}

export interface SpeechWindow extends Window {
  SpeechRecognition?: new () => SpeechRecognitionLike;
  webkitSpeechRecognition?: new () => SpeechRecognitionLike;
}

export const SPEECH_LANGUAGES = {
  en: "en-US",
  si: "si-LK",
  ta: "ta-LK",
} as const;
